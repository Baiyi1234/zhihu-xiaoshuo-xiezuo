"""Deterministic, offline features for Chinese fiction."""

import re
import statistics
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise

from document import DASH_TURN, body_chars, han, plain, quoted_spans, sentences


@dataclass(frozen=True)
class Feature:
    id: str
    name: str
    group: str
    formula: str
    unit: str
    sample: str
    minimum: int
    floor: float
    weight: float
    caveat: str

    @property
    def type(self):
        return "integer" if self.unit == "计数" else "number"


FEATURES = {}
DISTRIBUTIONS = {
    "character_bigrams": ("字符二元组", "chars", 2, 0, "去标点的字符二元组，次数最高的 50 项，其余归入「其他」。受人名、题材与截断影响。"),
    "character_trigrams": ("字符三元组", "chars", 3, 0, "去标点的字符三元组，次数最高的 50 项，其余归入「其他」。受人名、题材与截断影响。"),
    "function_words": ("高频虚词", "chars", 100, 0, "虚词表最长优先非重叠匹配，按词计数，义项靠词表近似。"),
    "sentence_length": ("句长分布", "sentences", 5, 0.25, "1–8、9–20、21–40、41+ 字，按句计数。省略号可能把一句切成两句。"),
    "sentence_length_change": ("相邻句长差", "sentence_pairs", 6, 0.16, "相邻句差值落入 ≤−12、−11 至 −1、0、1–11、≥12 字五档。跨段不相邻。"),
    "sentence_opening": ("句首形式", "sentences", 6, 0.20, "对白引号、代词、转折或时间标记、其他，按优先顺序匹配一次。"),
    "sentence_ending": ("句尾形式", "sentences", 6, 0.17, "疑问、感叹、省略、语气词、陈述或未闭合，按优先顺序计数。"),
    "punctuation_classes": ("标点类型", "punctuation", 8, 0.21, "对标点表的已知类别进行匹配，然后按类计数。"),
    "punctuation_combinations": ("标点组合", "punctuation", 8, 0.10, "统计紧邻的两个或以上标点，报告次数最高的 24 项与其他。"),
    "paragraph_length": ("段长分布", "paragraphs", 5, 0.23, "1–20、21–55、56–100、101+ 字，按段计数。硬换行影响划分。"),
    "paragraph_opening": ("段首形式", "paragraphs", 6, 0.15, "取每段首句形式。硬换行影响划分。"),
    "paragraph_ending": ("段尾形式", "paragraphs", 6, 0.15, "取每段末句形式。硬换行影响划分。"),
    "chapter_length": ("章长分布", "chapters", 2, 0, "1–500、501–1500、1501–3500、3501+ 字。标题识别影响样本。"),
    "dialogue_punctuation": ("对白标点形式", "dialogue_chars", 30, 0.20, "在疑似对白引文内按标点类别计数，忽略引号外的说话标签。"),
    "dialogue_modal": ("对白语气词", "dialogue_chars", 30, 0, "对白内按语气词词表最长优先匹配。句中同字可能为其他义项。"),
    "quote_styles": ("引号形式", "quotes", 3, 0.13, "按配对的外层引号或行首对白破折号计数。可能含引用或内心独白。"),
}
DISTRIBUTION_GROUP = {
    "sentence_length": "syntax", "sentence_length_change": "syntax",
    "sentence_opening": "syntax", "sentence_ending": "syntax",
    "punctuation_classes": "punctuation", "punctuation_combinations": "punctuation",
    "paragraph_length": "paragraph", "paragraph_opening": "paragraph",
    "paragraph_ending": "paragraph", "dialogue_punctuation": "dialogue", "quote_styles": "dialogue",
}
LEXICONS = {
    "function": ("虚词", "的 地 得 了 着 过 把 被 给 跟 向 往 在 对 从 就 才 也 都 还 仅 又 只 却 自"),
    "personal": ("人称代词", "我们 你们 他们 她们 它们 咱们 咱 我 你 他 她 它 您 自己 人家"),
    "deictic": ("指示代词", "这边 那边 这里 那里 这样 那样 这么 那么 这些 那些 这个 那个 这 那 此 彼"),
    "modal": ("语气词", "呀 啊 哦 喔 呗 嘛 呢 吧 啦 嘞 哇 哼"),
    "conj": ("连词", "因为 所以 如果 虽然 但是 可是 然而 而且 或者 否则 即使 直到 至于 于是 并且 不过 只要 既然 而 但"),
    "negative": ("否定词", "并没有 没有 不曾 不能 不会 不是 不要 别再 从未 从不 未必 不必 别 未 没 不"),
    "colloquial": ("口语标记", "咋 咋办 啥 咋样 甭 别急 得了 行啊 哪儿 搁这儿 挺 够呛 嘀咕 拿来 呗 哎 哎呀 唉 好嘞 算了 得亏 先别 干吗 马上 啥意思"),
}
INDIVIDUAL = {
    "function": "的 地 得 了 着 过 把 被 给 就 才 也 都 还 又 只 却",
    "personal": "我 你 他 她 我们 你们 他们 自己",
    "deictic": "这 那 这样 那样 这里 那里",
    "modal": "啊 吗 呢 吧 嘛 呀 呗",
    "conj": "因为 所以 但是 不过 可是 然而 如果 于是 直到",
    "negative": "没 不 别 没有 不会 不能",
}
PUNCT = {
    "comma": ("逗号", r"[,，]"), "period": ("句号", r"[。]|(?<![.\d])\.(?![.\d])"),
    "question": ("问号", r"[?？]"), "exclamation": ("叹号", r"[!！]"),
    "semicolon": ("分号", r"[;；]"), "colon": ("冒号", r"[:：]"),
    "list_comma": ("顿号", r"、"), "ellipsis": ("省略号", r"…+|\.{2,}"),
    "dash": ("破折号", r"—+|–+|--+"), "quote_curly": ("弯引号", r"[“”‘’]"),
    "quote_cjk": ("直角引号", r"[「」『』]"), "quote_ascii": ("半角双引号", r'"'),
    "parentheses": ("括号", r"[()（）\[\]【】]"), "book_title": ("书名号", r"[《》〈〉]"),
}
SYNTAX = {
    "turn": ("转折标记", r"不是.{1,28}而是|虽然.{1,30}(?:却|但)|却|但是|不过|可是|然而|反而|倒是"),
    "passive": ("被动格式标记", r"被(?=[\u3400-\u9fff]{1,8})|让[^，。！？]{1,6}给"),
    "disposal": ("处置格式标记", r"(?:把|将)(?=[\u3400-\u9fff]{2,})"),
    "cause": ("因果标记", r"因为|所以|因此|因而|以致"),
    "condition": ("假设条件标记", r"如果|只要|除非|否则|哪怕|万一"),
    "negation_contrast": ("否定转折模板", r"不是[^，。！？]{1,18}[，,]?(?:而是|是)|不(?:是|再)[^，。！？]{1,15}[，,](?:而|却)"),
    "parallel": ("并列格式标记", r"一边[^。！？]{1,28}一边|又[^。！？]{1,15}又|既[^。！？]{1,20}又"),
    "existence": ("存在或领有句首", r"^(?:有|没有|那儿有|这里有|屋里有)"),
}
TIME = re.compile(r"(?:\d{1,4}|[零〇一二三四五六七八九十百两半]{1,5})(?:年|个月|月|日|号|点(?:半|钟)?|分钟|秒钟|小时)(?:前|后)?|(?<!\d)\d{1,2}[:：]\d{2}(?!\d)|今天|昨天|明天|前天|后天|早上|上午|中午|下午|傍晚|晚上|凌晨|那天|这会儿|刚才|过了一会儿|当时")
NUMERIC = re.compile(r"\d+(?:[.．]\d+)?|[零〇一二三四五六七八九十百千万亿两半]{1,9}(?=[个只张次岁块元名位件份盒袋群碗瓶口条天点月号年分层栋间米])")
TAG = re.compile(r"(?:说|问|答|喊|叫|嘀咕|嚷|回道|应道|说道|问道|解释|反问|补了一句|开口)[说问道着了一句声]*\s*[：:]|[”」』\"]\s*[，,]?\s*(?:(?:我|他|她|[\u3400-\u9fff]{2,4})\s*)?(?:说|问|答|喊|回道|反问)(?=[，。；,.\s]|$)")
PUNCT_RUN = re.compile(r"""[，,。！？?!；;：:、…—.\-“”‘’「」『』"（）()]{2,}""")
_END = re.compile(r"""[”」』’“‘"）)]+$""")
_START = re.compile(r'^[\s“「『‘"—–]+')
TURN_HEAD = re.compile(r"^(?:但是|可是|不过|然而|于是|所以|因为|如果|只要|至于|倒是|可(?=[，,])|但|却)")
TIME_HEAD = re.compile(r"^(?:当时|那天|后来|这时|刚才|早上|晚上|过了一会儿|第二天|[零〇一二三四五六七八九十两\d]{1,5}[点年月日])")
PERSON_HEAD = re.compile(r"^(?:我|你|他|她|它|您|咱|自己|人家|我们|你们|他们|她们)")
MODAL_END = re.compile(r"[啊吗呢吧嘛呀呗啦哦喔嘞哇][。！？…!?.]*$")
HARD_EXCLUSIONS = re.compile(r"[「『“][^。！？?！]{0,12}[」』”]\s*(?:两个字|这几个字|这个词|这句话|几个字|一词|一字|二字)")


def _pattern(tokens):
    return re.compile("|".join(re.escape(token) for token in sorted(set(tokens), key=lambda s: (-len(s), s))))


LEX_PATTERN = {
    key: _pattern((value[1] + (" 吗" if key == "modal" else "")).split())
    for key, value in LEXICONS.items()
}
PUNC_PATTERN = {key: re.compile(value[1]) for key, value in PUNCT.items()}
SYN_PATTERN = {key: re.compile(value[1]) for key, value in SYNTAX.items()}


def add(key, name, group, formula, unit, sample, minimum, floor, weight, caveat):
    FEATURES[key] = Feature(key, name, group, formula, unit, sample, minimum, floor, weight, caveat)


def rate_metric(key, name, group, numerator, sample="chars", minimum=100, floor=4, weight=1,
                caveat="规则匹配可能含歧义，需结合上下文。"):
    add(key, name, group, f"{numerator} ÷ {sample} × 1000", "次/千单位", sample, minimum, floor, weight, caveat)


def fraction(key, name, group, numerator, sample, minimum, floor=0.10, weight=1,
             caveat="依赖对应文本单元的划分。"):
    add(key, name, group, f"{numerator} ÷ {sample}", "比例", sample, minimum, floor, weight, caveat)


def count_metric(key, name, sample, formula, caveat):
    add(key, name, "volume", formula, "计数", sample, 1, 1, 0, caveat)


def length_metrics(prefix, label, sample, group, minimum, floor, weights=(1, 0.7, 0.8, 0)):
    for suffix, name, formula, weight in zip(
        ("mean", "median", "std", "p90"),
        ("均值", "中位数", "标准差", "90%分位数"),
        ("算术平均", "50%分位", "总体标准差", "线性插值分位数"),
        weights,
    ):
        add(f"{prefix}_{suffix}", f"{label}{name}", group, f"{label}序列的{formula}", "字",
            sample, minimum, floor, weight, "正文实字，受分段或分句规则影响。")


for key, name, sample in [
    ("char_count", "正文字数", "chars"), ("han_count", "汉字数", "chars"),
    ("sent_count", "句子数", "sentences"), ("paragraph_count", "段落数", "paragraphs"),
    ("chapter_count", "章节数", "chapters"), ("scene_count", "场景数", "scenes"),
    ("dialogue_turns", "疑似对白轮次", "quotes"), ("dialogue_char_count", "对白字数", "dialogue_chars"),
    ("narration_char_count", "旁白字数", "narration_chars"),
    ("short_para_runs", "连续短段组数", "paragraphs"),
    ("consecutive_dialogue_runs", "连续对白段组数", "paragraphs"),
    ("max_dialogue_run", "最长连续对白段组", "paragraphs"),
    ("max_short_para_run", "最长连续短段组", "paragraphs"),
]:
    count_metric(key, name, sample, f"统计{name}" + ("，连续组至少相邻两段，短段≤20字" if "组" in name else ""), "篇幅或排版影响计数。")

for key, (name, words) in LEXICONS.items():
    rate_metric(f"lex_{key}", name + "密度", "lexicon", f"{name}表最长优先匹配计数",
                floor=6, weight=1.3)
    for word in INDIVIDUAL.get(key, "").split():
        rate_metric(f"{key}.{word}", f"「{word}」频率", "lexicon",
                    f"{name}表匹配「{word}」次数", minimum=180, floor=3, weight=0.22)
rate_metric("time_density", "时间表达密度", "lexicon", "时间正则匹配次数", floor=3)
rate_metric("numeric_density", "数字表达密度", "lexicon", "阿拉伯数值或带量词的汉字数值匹配次数", floor=3)
fraction("digit_share", "阿拉伯数字字符占比", "lexicon", "十进制数字字符数", "chars", 100, 0.02)
fraction("han_share", "汉字占实字比例", "lexicon", "汉字数", "chars", 100, 0.10, 0)
fraction("char_ttr", "字符类型占比", "lexicon", "不同的小写实字数", "chars", 60, 0.10, 0,
         "篇幅越长通常越低，直接报告用于参考。")
fraction("bigram_ttr", "段内二元组类型占比", "lexicon", "不同段内二元组数", "bigrams", 70, 0.12, 0)
add("mattr_64", "局部字符丰富度", "lexicon", "64 字窗口内不同实字数 ÷ 64，按每 16 字步进后求均值",
    "比例", "chars", 80, 0.055, 0.75, "字符类型为词汇丰富度代理量，人名与篇幅仍会影响。")
fraction("repeated_bigram_share", "重复二元组位置占比", "lexicon", "出现≥2次的二元组的全部出现次数",
         "bigrams", 100, 0.11, 0, "主题词与篇幅会改变该值，直接报告用于参考。")

length_metrics("sentence", "句长", "sentences", "syntax", 5, 3.5)
length_metrics("paragraph", "段长", "paragraphs", "paragraph", 5, 8)
length_metrics("chapter", "章长", "chapters", "paragraph", 3, 200, (0, 0, 0, 0))
length_metrics("dialogue", "对白长", "quotes", "dialogue", 3, 5)

for key, label in (("short", "1–8字"), ("medium", "9–20字"), ("long", "21–40字"), ("very_long", "41字以上")):
    fraction(f"sentence_{key}", f"{label}句比例", "syntax", f"{label}句数", "sentences", 5)
for key, label in (("question", "疑问"), ("exclaim", "感叹")):
    fraction(f"sentence_{key}", f"{label}句比例", "syntax", f"{label}标点收尾的句数", "sentences", 6)
fraction("sentence_similar_run", "相邻句式近似率", "syntax", "句首同类、句尾同类且句长差≤4字的邻接对",
         "sentence_pairs", 6, 0.12, 0.75, "表层口径，无法判定语义或修辞是否相同。")
add("sentence_abs_delta", "相邻句长平均变化", "syntax", "同段相邻句长的绝对差均值", "字",
    "sentence_pairs", 5, 4, 0.8, "句长变化受分句方式影响。")
for key, (name, _) in SYNTAX.items():
    rate_metric(f"syntax_{key}", name, "syntax", name + "匹配次数", minimum=130, floor=3,
                weight=0.6, caveat="表面词形模板，可能混入同形词或漏收变体。")

for key, (name, _) in PUNCT.items():
    rate_metric(f"punct_{key}", name + "密度", "punctuation", name + "匹配次数",
                minimum=90, floor=6 if key in {"comma", "period"} else 3,
                weight=0.75)
rate_metric("punct_combinations", "连续标点密度", "punctuation", "连续至少两个标点的组数", minimum=90, floor=5)
fraction("single_sentence_para_share", "单句成段比例", "paragraph", "恰有一句的段数", "paragraphs", 4, 0.15)
fraction("short_para_share", "短段比例", "paragraph", "≤20字的段数", "paragraphs", 4, 0.16)
fraction("long_para_share", "长段比例", "paragraph", "≥56字的段数", "paragraphs", 4, 0.16)
fraction("paragraph_length_switch", "相邻长短段切换率", "paragraph", "相邻两段在20字临界值两侧的对数",
         "paragraph_pairs", 5, 0.18)
fraction("paragraph_repeated_start", "相邻段落同起笔率", "paragraph", "相邻两段前3实字相同的对数",
         "paragraph_pairs", 4, 0.13, 1, "起笔相同也可能是有意反复。")
add("paragraph_abs_delta", "相邻段长平均变化", "paragraph", "相邻段长绝对差均值", "字",
    "paragraph_pairs", 5, 9, 0.75, "硬换行影响段落口径。")
fraction("dialogue_share", "对白字数占比", "dialogue", "疑似对白实字数", "chars", 120, 0.14, 1.4)
add("dialogue_narration_ratio", "对白与旁白长度比", "dialogue", "疑似对白字数 ÷ 旁白字数",
    "倍", "narration_chars", 25, 0.45, 0.45, "纯对白时无分母。")
fraction("dialogue_standalone_share", "对白独立成段比例", "dialogue", "仅引文或破折号对白的段数",
         "paragraphs", 5, 0.15)
fraction("dialogue_consecutive_share", "连着写对白的段落对比例", "dialogue", "相邻两段均含对白的对数",
         "paragraph_pairs", 5, 0.16)
rate_metric("dialogue_tag_density", "对白提示语密度", "dialogue", "带冒号等边界的说话词匹配次数", minimum=110, floor=5)
rate_metric("dialogue_modal_density", "对白语气词密度", "dialogue", "对白语气词次数", "dialogue_chars", 30, 12)
for mark, label in (("question", "问号"), ("exclamation", "叹号"), ("ellipsis", "省略号"), ("comma", "逗号")):
    rate_metric(f"dialogue_punct_{mark}", "对白" + label + "密度", "dialogue", f"对白内{label}次数",
                "dialogue_chars", 50, 10, 0.55)


def quantile(values, probability):
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * probability
    index = int(position)
    fraction_part = position - index
    return ordered[index] + (ordered[min(index + 1, len(ordered) - 1)] - ordered[index]) * fraction_part


def _rounded(value):
    return None if value is None else round(value, 6)


def _ratio(numerator, denominator, scale=1):
    return None if not denominator else scale * numerator / denominator


def _bucket(value, edges, labels):
    for index, edge in enumerate(edges):
        if value <= edge:
            return labels[index]
    return labels[-1]


def _opening(text):
    if text.startswith(tuple('“「『"—')):
        return "对白标记"
    for pattern, name in ((PERSON_HEAD, "人称"), (TURN_HEAD, "连转词"), (TIME_HEAD, "时间")):
        if pattern.search(text):
            return name
    return "其他"


def _ending(text):
    unit = _END.sub("", text)
    endings = (("疑问", r"[?？][？！!?]*$"), ("感叹", r"[!！]$"), ("省略", r"(?:…+|\.{2,})$"))
    for label, expression in endings:
        if re.search(expression, unit):
            return label
    if MODAL_END.search(unit):
        return "语气词"
    return "陈述" if re.search(r"[。.]$", unit) else "未闭合"


def _similar_sentences(left, right):
    return (abs(len(body_chars(left)) - len(body_chars(right))) <= 4
            and _opening(left) == _opening(right) and _ending(left) == _ending(right))


def _runs(flags, boundaries):
    longest = groups = count = 0
    for index, flag in enumerate(flags):
        if index in boundaries:
            groups += count >= 2
            longest = max(count, longest)
            count = 0
        if flag:
            count += 1
        elif count:
            groups += count >= 2
            longest = max(count, longest)
            count = 0
    return groups + (count >= 2), max(longest, count)


def _limited(counter, limit):
    items = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    top = dict(items[:limit])
    if len(items) > limit:
        top["〈其他〉"] = sum(count for _, count in items[limit:])
    return top


@dataclass
class Measurement:
    features: dict
    support: dict
    distributions: dict
    channels: dict
    paragraph_facts: list

    def fingerprint(self):
        return {
            "features": self.features, "support": self.support,
            "distributions": self.distributions, "channels": self.channels,
        }


def _dialogue_parts(texts):
    joined = "\n".join(texts)
    quotes = []
    cursor = 0
    narration = []
    exclusions = {(match.start(), match.end()) for match in HARD_EXCLUSIONS.finditer(joined)}
    quote_spans = [(start - 1, end + 1, joined[start:end], style)
                   for start, end, style in quoted_spans(joined)
                   if not any(start - 1 == left and end < right for left, right in exclusions)]
    dash_spans = [(match.start(), match.end(), match[1], "行首破折号")
                  for match in DASH_TURN.finditer(joined)]
    spans = sorted(quote_spans + dash_spans, key=lambda row: (row[0], -row[1]))
    sections = []
    for start, end, content, style in spans:
        if start < cursor:
            continue
        narration.append(joined[cursor:start])
        quotes.append((content, style))
        sections.append((start, end))
        cursor = end
    narration.append(joined[cursor:])
    facts = []
    cursor = section_index = 0
    for text in texts:
        end = cursor + len(text)
        while section_index < len(sections) and sections[section_index][1] <= cursor:
            section_index += 1
        covered = 0
        for index in range(section_index, len(sections)):
            left, right = sections[index]
            if left >= end:
                break
            covered += len(body_chars(joined[max(cursor, left):min(end, right)]))
        length = len(body_chars(text))
        facts.append((covered, bool(length and covered == length)))
        cursor = end + 1
    return quotes, narration, facts


def _measure(texts, chapters, scenes, include_channels=True, include_ngrams=True, recognize_dialogue=True):
    chars_by_para = [body_chars(text.lower()) for text in texts]
    chars = "".join(chars_by_para)
    total = len(chars)
    boundaries = set(index for index in range(1, len(texts)) if scenes[index] != scenes[index - 1])
    para_lengths = [len(part) for part in chars_by_para]
    paragraphs_sents = [[sentence[2] for sentence in sentences(text)] for text in texts]
    units = [unit for group in paragraphs_sents for unit in group]
    lengths = [len(body_chars(unit)) for unit in units]
    openings = [_opening(unit) for unit in units]
    endings = [_ending(unit) for unit in units]
    sentence_pairs = [pair for group in paragraphs_sents for pair in pairwise(group)]
    deltas = [len(body_chars(right)) - len(body_chars(left)) for left, right in sentence_pairs]
    neighbor_paras = [(a, b) for index, (a, b) in enumerate(pairwise(para_lengths), 1) if index not in boundaries]
    joined = "\n".join(texts)
    if recognize_dialogue:
        quotes, narration, facts = _dialogue_parts(texts)
    else:
        quotes, narration, facts = [], texts, [(0, False)] * len(texts)
    quoted_text = "\n".join(content for content, _ in quotes)
    dialogue_chars = len(body_chars(quoted_text))
    narration_chars = total - dialogue_chars
    q_lens = [len(body_chars(content)) for content, _ in quotes]
    paragraph_openings = [_opening(group[0]) for group in paragraphs_sents if group]
    paragraph_endings = [_ending(group[-1]) for group in paragraphs_sents if group]
    is_dialogue = [coverage > 0 for coverage, _ in facts]
    dialogue_runs, dialogue_longest = _runs(is_dialogue, boundaries)
    short_runs, short_longest = _runs([size <= 20 for size in para_lengths], boundaries)
    ngrams = {n: Counter(part[i:i + n] for part in chars_by_para for i in range(len(part) - n + 1))
              for n in (2, 3) if include_ngrams or n == 2}
    bigrams = ngrams[2]
    lex_counts = {key: Counter(match.group() for match in pattern.finditer(joined))
                  for key, pattern in LEX_PATTERN.items()}
    punctuation = {key: len(pattern.findall(joined)) for key, pattern in PUNC_PATTERN.items()}
    dialogue_punc = {key: len(pattern.findall(quoted_text)) for key, pattern in PUNC_PATTERN.items()}
    dialect = Counter(match.group() for match in LEX_PATTERN["modal"].finditer(quoted_text))
    chapter_lengths = Counter()
    for key, size in zip(chapters, para_lengths):
        chapter_lengths[key] += size
    support = {
        "chars": total, "sentences": len(units), "paragraphs": len(texts),
        "chapters": len(chapter_lengths), "scenes": len(set(scenes)),
        "sentence_pairs": len(sentence_pairs), "paragraph_pairs": len(neighbor_paras),
        "dialogue_chars": dialogue_chars, "narration_chars": narration_chars, "quotes": len(quotes),
        "punctuation": sum(punctuation.values()), "bigrams": sum(bigrams.values()),
    }
    features = {}
    def put_rate(key, number, denominator="chars", scale=1000):
        features[key] = _ratio(number, support[denominator], scale)

    def put_lengths(key, values):
        features[f"{key}_mean"] = statistics.mean(values) if values else None
        features[f"{key}_median"] = statistics.median(values) if values else None
        features[f"{key}_std"] = statistics.pstdev(values) if values else None
        features[f"{key}_p90"] = quantile(values, 0.9)

    features.update(
        char_count=total, han_count=sum(map(han, chars)), sent_count=len(units),
        paragraph_count=len(texts), chapter_count=len(chapter_lengths), scene_count=len(set(scenes)),
        dialogue_turns=len(quotes), dialogue_char_count=dialogue_chars, narration_char_count=narration_chars,
        short_para_runs=short_runs, consecutive_dialogue_runs=dialogue_runs,
        max_dialogue_run=dialogue_longest, max_short_para_run=short_longest,
    )
    for key, counts in lex_counts.items():
        put_rate(f"lex_{key}", sum(counts.values()))
        for word in INDIVIDUAL.get(key, "").split():
            put_rate(f"{key}.{word}", counts[word])
    put_rate("time_density", len(TIME.findall(joined)))
    put_rate("numeric_density", len(NUMERIC.findall(joined)))
    put_rate("digit_share", sum(char.isdecimal() for char in chars), scale=1)
    put_rate("han_share", features["han_count"], scale=1)
    put_rate("char_ttr", len(set(chars)), scale=1)
    put_rate("bigram_ttr", len(bigrams), "bigrams", 1)
    put_rate("repeated_bigram_share", sum(value for value in bigrams.values() if value >= 2), "bigrams", 1)
    features["mattr_64"] = (statistics.mean(len(set(chars[i:i + 64])) for i in range(0, total - 63, 16)) / 64
                           if total >= 64 else None)
    put_lengths("sentence", lengths)
    put_lengths("paragraph", para_lengths)
    put_lengths("chapter", list(chapter_lengths.values()))
    put_lengths("dialogue", q_lens)
    sentence_bins = Counter(_bucket(size, (8, 20, 40), ("short", "medium", "long", "very_long"))
                            for size in lengths)
    for key in ("short", "medium", "long", "very_long"):
        put_rate(f"sentence_{key}", sentence_bins[key], "sentences", 1)
    put_rate("sentence_question", endings.count("疑问"), "sentences", 1)
    put_rate("sentence_exclaim", endings.count("感叹"), "sentences", 1)
    put_rate("sentence_similar_run", sum(_similar_sentences(left, right) for left, right in sentence_pairs),
             "sentence_pairs", 1)
    features["sentence_abs_delta"] = statistics.mean(map(abs, deltas)) if deltas else None
    for key, pattern in SYN_PATTERN.items():
        count = sum(len(pattern.findall(_START.sub("", unit))) for unit in units)
        put_rate(f"syntax_{key}", count)
    for key, number in punctuation.items():
        put_rate(f"punct_{key}", number)
    punct_combos = Counter(PUNCT_RUN.findall(joined))
    put_rate("punct_combinations", sum(punct_combos.values()))
    put_rate("single_sentence_para_share", sum(len(group) == 1 for group in paragraphs_sents), "paragraphs", 1)
    put_rate("short_para_share", sum(size <= 20 for size in para_lengths), "paragraphs", 1)
    put_rate("long_para_share", sum(size >= 56 for size in para_lengths), "paragraphs", 1)
    put_rate("paragraph_length_switch", sum((a <= 20) != (b <= 20) for a, b in neighbor_paras), "paragraph_pairs", 1)
    repeated = sum(len(a) >= 3 and a[:3] == b[:3] for index, (a, b) in enumerate(pairwise(chars_by_para), 1)
                   if index not in boundaries)
    put_rate("paragraph_repeated_start", repeated, "paragraph_pairs", 1)
    features["paragraph_abs_delta"] = statistics.mean(abs(a - b) for a, b in neighbor_paras) if neighbor_paras else None
    put_rate("dialogue_share", dialogue_chars, scale=1)
    put_rate("dialogue_narration_ratio", dialogue_chars, "narration_chars", 1)
    put_rate("dialogue_standalone_share", sum(standalone for _, standalone in facts), "paragraphs", 1)
    put_rate("dialogue_consecutive_share", sum(a and b for index, (a, b) in enumerate(pairwise(is_dialogue), 1)
             if index not in boundaries), "paragraph_pairs", 1)
    put_rate("dialogue_tag_density", len(TAG.findall(joined)))
    put_rate("dialogue_modal_density", sum(dialect.values()), "dialogue_chars")
    for key in ("question", "exclamation", "ellipsis", "comma"):
        put_rate(f"dialogue_punct_{key}", dialogue_punc[key], "dialogue_chars")

    distributions = {
        "function_words": dict(lex_counts["function"]), "sentence_length": dict(sentence_bins),
        "sentence_length_change": dict(Counter(_bucket(x, (-12, -1, 0, 11),
                                       ("≤−12", "−11至−1", "0", "1至11", "≥12")) for x in deltas)),
        "sentence_opening": dict(Counter(openings)), "sentence_ending": dict(Counter(endings)),
        "punctuation_classes": {key: value for key, value in punctuation.items() if value},
        "punctuation_combinations": _limited(punct_combos, 24),
        "paragraph_length": dict(Counter(_bucket(size, (20, 55, 100),
                                         ("1–20", "21–55", "56–100", "101+")) for size in para_lengths)),
        "paragraph_opening": dict(Counter(paragraph_openings)), "paragraph_ending": dict(Counter(paragraph_endings)),
        "chapter_length": dict(Counter(_bucket(size, (500, 1500, 3500),
                                       ("1–500", "501–1500", "1501–3500", "3501+")) for size in chapter_lengths.values())),
        "dialogue_punctuation": {key: value for key, value in dialogue_punc.items() if value},
        "dialogue_modal": dict(dialect), "quote_styles": dict(Counter(style for _, style in quotes)),
    }
    if include_ngrams:
        distributions.update(character_bigrams=_limited(bigrams, 50), character_trigrams=_limited(ngrams[3], 50))
    channels = {}
    if include_channels:
        for label, parts in (("dialogue", [item[0] for item in quotes]),
                             ("narration", [part for region in narration for part in region.splitlines()])):
            parts = [part for part in parts if body_chars(part)]
            channel = _measure(parts, ["c"] * len(parts), ["s"] * len(parts),
                               include_channels=False, include_ngrams=False, recognize_dialogue=False)
            channels[label] = {
                "support": channel.support,
                "features": {key: value for key, value in channel.features.items()
                             if FEATURES[key].group in {"lexicon", "syntax", "punctuation"}},
            }
    paragraph_facts = [{"chars": length, "dialogue_chars": fact[0],
                        "sentence_lengths": [len(body_chars(unit)) for unit in group],
                        "similar_sentence_pairs": sum(_similar_sentences(left, right) for left, right in pairwise(group))}
                       for length, fact, group in zip(para_lengths, facts, paragraphs_sents)]
    return Measurement({key: _rounded(value) for key, value in features.items()},
                       support, distributions, channels, paragraph_facts)


def measure(paragraphs, include_channels=True, include_ngrams=True):
    paragraphs = list(paragraphs)
    return _measure([plain(paragraph.text) for paragraph in paragraphs],
                    [paragraph.chapter for paragraph in paragraphs],
                    [paragraph.scene for paragraph in paragraphs], include_channels, include_ngrams)

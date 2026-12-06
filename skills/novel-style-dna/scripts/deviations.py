"""Locate actionable clusters and carry exact paragraph anchors into revision tasks."""

import re
from collections import defaultdict
from itertools import pairwise

from common import ALGORITHM_VERSION, InputError, sha
from document import body_chars, plain, sentences
from metrics import NUMERIC, TIME, TURN_HEAD, measure
from profile_model import array, obj, string_list, text
from scoring import quantitative

ISSUES = {
    "long_sentences": (("sentence_mean", "sentence_long", "sentence_very_long"), "high",
                       "先辨认句中相继发生的动作或视角变化，再在自然停顿处拆开。",
                       "超长句减少，动作顺序与因果保持一致。"),
    "short_sentence_runs": (("sentence_short", "single_sentence_para_share"), "high",
                            "只合并动作相连且同一视角的短句，让转折处仍有合适的停顿。",
                            "短句连排减少，场景重点和停顿清楚。"),
    "dense_paragraph": (("paragraph_mean", "long_para_share"), "high",
                         "在新动作、换人开口或察觉异常的位置换段。",
                         "过长段落减少，连续动作与对白归属清楚。"),
    "dialogue_balance": (("dialogue_share", "dialogue_consecutive_share"), "both",
                          "核对场景对对白的需要。用人物可见的动作、回应或简短对白调整节奏。",
                          "对白比例更接近允许区间，保留说话者、用意和信息。"),
    "repeated_opening": (("paragraph_repeated_start", "sentence_similar_run"), "high",
                         "改动相邻段句重复的起笔，先保留有意回环和伏笔。",
                         "无意复写减少，人物视角稳定。"),
    "time_and_numbers": (("time_density", "numeric_density", "digit_share"), "high",
                         "核对数字或时间在情节里的作用，再收掉解释性的重复报数。",
                         "无情节用途的报数减少，截止时间、价钱和关键顺序保留。"),
    "punctuation_habit": (("punct_exclamation", "punct_dash", "punct_ellipsis", "punct_combinations"), "high",
                          "朗读标点前后的话，删掉重复标示的停顿或感叹，保留必要的中断。",
                          "重复标点减少，对白语气和读点清楚。"),
    "turning_markers": (("syntax_turn", "syntax_cause", "syntax_negation_contrast", "syntax_parallel"), "high",
                        "找出哪两件事真正构成转折或因果，优先让事件顺序承担说明。",
                        "密集的显式连接结构减少，需要交代的因果依然可追踪。"),
    "speech_tags": (("dialogue_tag_density",), "high", "有清楚归属的对话可用动作接转，保留会混淆说话人的提示。",
                    "重复提示语减少，每句对白仍可识别说话人。"),
}
SEMANTIC_REVIEW = ["抽象议论与情绪解释", "人物声线混同", "信息释放偏差",
                   "人物注意力与生活细节", "修辞和留白", "角色、关系及核心情节的原创性"]
BASE_PROTECTION = ["关键事件与因果", "人物身份、口吻与关系", "重要时间线", "伏笔与后续剧情所需信息"]


def preservation(value=None):
    value = {} if value is None else obj(value, "保留信息")
    must_include = string_list(value.get("must_include", []), "must_include")
    facts, seen = [], set()
    for fact in array(value.get("plot_facts", []), "plot_facts"):
        obj(fact, "plot_facts 条目")
        key = text(fact.get("id"), "fact.id")
        if key in seen:
            raise InputError(f"重复的情节事实 ID：{key}")
        seen.add(key)
        facts.append({"id": key, "description": text(fact.get("description"), "fact.description")})
    return {"must_include": must_include, "plot_facts": facts}


def _strongest(rows, keys, direction):
    candidates = [rows[key] for key in keys if key in rows and rows[key]["needs_revision"]
                  and (direction == "both" or rows[key]["direction"] == direction)]
    return max(candidates, key=lambda row: row["deviation"] * row["reliability"], default=None)


def _anchor_sentences(paragraph, issue):
    spans = sentences(paragraph.text)
    if issue == "long_sentences":
        spans = sorted(spans, key=lambda row: -len(body_chars(row[2])))[:2]
    elif issue == "time_and_numbers":
        spans = [row for row in spans if TIME.search(row[2]) or NUMERIC.search(row[2])][:4]
    elif issue == "turning_markers":
        heads = [row for row in spans if TURN_HEAD.search(row[2])]
        spans = (heads or spans)[:3]
    else:
        spans = spans[:3]
    return [{"start": paragraph.start + start, "end": paragraph.start + end,
             "raw_text": paragraph.text[start:end]} for start, end, _ in spans]


def _task(document, paragraph, neighbors, issue, row, level, evidence, protected, task_instruction=None):
    if issue in ISSUES:
        _, _, instruction, criteria = ISSUES[issue]
    else:
        instruction = task_instruction["revision_instruction"]
        criteria = task_instruction["acceptance_criteria"]
    task_id = "rev-" + sha(paragraph.id + ":" + issue)[:14]
    return {
        "task_id": task_id, "document_version": document.version, **paragraph.locator(),
        "original_text": paragraph.text,
        "surrounding_context": {"before": neighbors[0], "after": neighbors[1]},
        "deviation_type": issue, "severity": level, "observed_feature": row,
        "target_feature": {"interval": row.get("target_interval"), "description": criteria,
                           "feature_id": row.get("feature_id")},
        "revision_instruction": instruction,
        "preserved_information": [*BASE_PROTECTION, *protected["must_include"],
                                  *(fact["description"] for fact in protected["plot_facts"])],
        "acceptance_criteria": criteria, "evidence_scope": evidence, "sentences": _anchor_sentences(paragraph, issue),
    }


def _rank(issue, row, paragraph, facts):
    chars = facts["chars"]
    lengths = facts["sentence_lengths"]
    if issue == "long_sentences":
        return max(lengths, default=0) if max(lengths, default=0) >= 30 else 0
    if issue == "short_sentence_runs":
        return sum(size <= 8 for size in lengths) if chars <= 38 else 0
    if issue == "dense_paragraph":
        return chars if chars >= 60 else 0
    if issue == "dialogue_balance":
        if row["direction"] == "high":
            return facts["dialogue_chars"]
        return max(0, chars - facts["dialogue_chars"])
    if issue == "time_and_numbers":
        return len(TIME.findall(paragraph.text)) + len(NUMERIC.findall(paragraph.text))
    if issue == "punctuation_habit":
        mark = row["feature_id"]
        if mark == "punct_combinations":
            return len(re.findall(r"[!?！？]{2,}|…{3,}|—{3,}|[，,。]{2,}", paragraph.text))
        patterns = {"punct_exclamation": r"[!！]", "punct_dash": r"—+|–+|--+", "punct_ellipsis": r"…+|\.{2,}"}
        return len(re.findall(patterns[mark], paragraph.text))
    if issue == "turning_markers":
        return sum(paragraph.text.count(word) for word in
                                     ("但是", "却", "因为", "所以", "不是", "而是", "一边", "不仅", "并且", "又"))
    if issue == "repeated_opening":
        return facts["similar_sentence_pairs"] if row["feature_id"] == "sentence_similar_run" else 0
    if issue == "speech_tags":
        return sum(paragraph.text.count(word) for word in ("说：", "问：", "喊：", "答：", "道："))
    return 1


def _scopes(paragraphs, active_ids, window_size):
    by_scene = defaultdict(list)
    for paragraph in paragraphs:
        by_scene[paragraph.scene].append(paragraph)
    for scene, rows in by_scene.items():
        if not any(row.id in active_ids for row in rows):
            continue
        yield "scene", scene, rows
        count = len(rows)
        if count > window_size:
            stride = max(1, window_size // 2)
            starts = sorted({*range(0, count - window_size + 1, stride), count - window_size})
            for start in starts:
                window = rows[start:start + window_size]
                if any(row.id in active_ids for row in window):
                    yield "window", f"{scene}/{window[0].id}-{window[-1].id}", window


def _summary(scope, name, rows, measured, comparison):
    signals = {key: value for key, value in comparison["numeric"].items() if value["needs_revision"]}
    return {"scope": scope, "id": name, "paragraph_ids": [row.id for row in rows],
            "lines": [rows[0].line, rows[-1].line], "support": measured.support,
            "index": comparison["index"], "signals": signals}


def locate(document, profile, active_ids=None, window_size=5, limit=12, protected=None, editor_tasks=None,
           complete_chapter=None, full=False):
    if not 3 <= window_size <= 40 or not 1 <= limit <= 100:
        raise InputError("窗口限定 3–40 段，任务上限 1–100")
    paragraphs = document.paragraphs
    if active_ids is None:
        active_ids = {row.id for row in paragraphs}
    protected = preservation(protected)
    neighbors = {row.id: (paragraphs[index - 1].text if index else None,
                          paragraphs[index + 1].text if index + 1 < len(paragraphs) else None)
                 for index, row in enumerate(paragraphs)}
    summaries, proposed = [], {}

    def offer(row, issue, signal, scope, evidence=None, editor=None):
        force = editor is not None or (evidence or {}).get("scope") == "sentence"
        strength = 9 if editor else 3.5 if force else signal["deviation"] * signal["reliability"]
        severity = editor["severity"] if editor else "high" if strength >= 1.15 else "review"
        key = (row.id, issue)
        if key not in proposed or proposed[key][0] < strength:
            proposed[key] = (strength, _task(document, row, neighbors[row.id], issue, signal, severity,
                                             evidence or scope, protected, editor))

    for scope_type, name, rows in _scopes(paragraphs, active_ids, window_size):
        measurement = measure(rows, include_channels=False, include_ngrams=False)
        compared = quantitative(measurement, profile, include_channels=False)
        scope = _summary(scope_type, name, rows, measurement, compared)
        summaries.append(scope)
        facts = dict(zip((row.id for row in rows), measurement.paragraph_facts))
        # Small passages are examined through their neighbors when the scene is large.
        if scope_type == "scene" and len(rows) > window_size * 2:
            continue
        for issue, (keys, direction, _, _) in ISSUES.items():
            signal = _strongest(compared["numeric"], keys, direction)
            if signal is None:
                continue
            ranked = sorted((row for row in rows if row.id in active_ids),
                            key=lambda row: -_rank(issue, signal, row, facts[row.id]))
            if ranked and _rank(issue, signal, ranked[0], facts[ranked[0].id]) > 0:
                offer(ranked[0], issue, signal, scope)

    fits = profile["feature_distributions"]["numeric"]
    sentence_fit = fits.get("sentence_p90")
    if sentence_fit and sentence_fit["eligible_sources"] and profile["feature_weights"].get("sentence_mean", 0):
        threshold = max(42, round(sentence_fit["high"] * 1.24))
        for paragraph in paragraphs:
            if paragraph.id not in active_ids:
                continue
            lengths = [len(body_chars(part[2])) for part in sentences(plain(paragraph.text))]
            actual = max(lengths, default=0)
            if actual >= threshold:
                signal = {"feature_id": "sentence_max", "actual": actual,
                          "target_interval": [0, threshold - 1], "direction": "high",
                          "deviation": round((actual - threshold + 1) / max(10, threshold / 4), 5),
                          "reliability": sentence_fit["reliability"], "unit": "字"}
                evidence = {"scope": "sentence", "id": paragraph.id, "paragraph_ids": [paragraph.id]}
                offer(paragraph, "long_sentences", signal, None, evidence)

    for left, right in pairwise(paragraphs):
        if left.scene != right.scene or right.id not in active_ids:
            continue
        opening = body_chars(plain(left.text))[:5]
        repeated = len(opening) >= 5 and body_chars(plain(right.text)).startswith(opening)
        if repeated and profile["feature_weights"].get("paragraph_repeated_start", 0):
            evidence = {"scope": "neighbor_pair", "paragraph_ids": [left.id, right.id]}
            signal = {"feature_id": "equal_opening", "actual": opening, "target_interval": None,
                      "direction": "high", "deviation": 1, "reliability": 0.55}
            offer(right, "repeated_opening", signal, None, evidence)
    by_id = {row.id: row for row in paragraphs}
    for row in editor_tasks or []:
        obj(row, "编辑任务")
        paragraph_id = text(row.get("paragraph_id"), "paragraph_id")
        paragraph = by_id.get(paragraph_id)
        if not paragraph or paragraph.digest != row.get("original_text_hash") or document.version != row.get("document_version"):
            raise InputError(f"编辑任务锚点已变化：{paragraph_id}")
        code = text(row.get("deviation_type"), "deviation_type")
        if code in ISSUES or not code.startswith("editor_"):
            raise InputError("语义修订任务使用 editor_ 前缀")
        if row.get("severity") not in ("review", "high"):
            raise InputError("编辑任务严重度应为 review 或 high")
        for key in ("observation", "revision_instruction", "acceptance_criteria"):
            text(row.get(key), key)
        signal = {"feature_id": None, "actual": row["observation"], "target_interval": None,
                  "origin": "editor", "direction": None}
        offer(paragraph, code, signal, {"scope": "editor", "paragraph_ids": [paragraph.id]}, editor=row)
    if complete_chapter:
        chapters = [complete_chapter] if complete_chapter != "latest" else [paragraphs[-1].chapter]
        for name in chapters:
            rows = [row for row in paragraphs if row.chapter == name]
            if not rows:
                raise InputError(f"找不到有正文的章节：{name}")
            measurement = measure(rows, include_channels=False, include_ngrams=False)
            compared = quantitative(measurement, profile, include_channels=False)
            summaries.append(_summary("chapter", name, rows, measurement, compared))
    elif full:
        chapters = defaultdict(list)
        for paragraph in paragraphs:
            chapters[paragraph.chapter].append(paragraph)
        for name, rows in chapters.items():
            measurement = measure(rows, include_channels=False, include_ngrams=False)
            summaries.append(_summary("chapter", name, rows, measurement, quantitative(measurement, profile, False)))
    sorted_tasks = sorted(proposed.values(), key=lambda item: (-item[0], item[1]["line"], item[1]["deviation_type"]))
    return {"kind": "revision_tasks", "algorithm_version": ALGORITHM_VERSION, "document_version": document.version,
            "profile_id": profile["profile_id"], "layout": document.layout(), "scopes": summaries,
            "tasks": [task for _, task in sorted_tasks[:limit]], "candidate_task_count": len(sorted_tasks),
            "semantic_review_dimensions": SEMANTIC_REVIEW, "protected": protected}

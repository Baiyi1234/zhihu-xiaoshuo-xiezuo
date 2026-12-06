# 客观指标字典
同一份字典供提取、对比、定位和验证共用。正文实字为 Unicode 字母和数字，常用汉字另计。每一非空物理行视为一段。Markdown 标题、数字章号、显式场景标题及分隔线进入结构，文件信息和代码块被跳过。无分母记 JSON null。配对引号和行首破折号提供疑似对白。一起读实际段落来处理引用、独白与异体标点。

## 标量

| 特征 ID | 名称 | 计算公式 | 单位 | 类型 | 样本口径 | 最低样本 | 误差来源 |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| char_count | 正文字数 | 统计正文字数 | 计数 | integer | volume · chars | 1 | 篇幅或排版影响计数。 |
| han_count | 汉字数 | 统计汉字数 | 计数 | integer | volume · chars | 1 | 篇幅或排版影响计数。 |
| sent_count | 句子数 | 统计句子数 | 计数 | integer | volume · sentences | 1 | 篇幅或排版影响计数。 |
| paragraph_count | 段落数 | 统计段落数 | 计数 | integer | volume · paragraphs | 1 | 篇幅或排版影响计数。 |
| chapter_count | 章节数 | 统计章节数 | 计数 | integer | volume · chapters | 1 | 篇幅或排版影响计数。 |
| scene_count | 场景数 | 统计场景数 | 计数 | integer | volume · scenes | 1 | 篇幅或排版影响计数。 |
| dialogue_turns | 疑似对白轮次 | 统计疑似对白轮次 | 计数 | integer | volume · quotes | 1 | 篇幅或排版影响计数。 |
| dialogue_char_count | 对白字数 | 统计对白字数 | 计数 | integer | volume · dialogue_chars | 1 | 篇幅或排版影响计数。 |
| narration_char_count | 旁白字数 | 统计旁白字数 | 计数 | integer | volume · narration_chars | 1 | 篇幅或排版影响计数。 |
| short_para_runs | 连续短段组数 | 统计连续短段组数，连续组至少相邻两段，短段≤20字 | 计数 | integer | volume · paragraphs | 1 | 篇幅或排版影响计数。 |
| consecutive_dialogue_runs | 连续对白段组数 | 统计连续对白段组数，连续组至少相邻两段，短段≤20字 | 计数 | integer | volume · paragraphs | 1 | 篇幅或排版影响计数。 |
| max_dialogue_run | 最长连续对白段组 | 统计最长连续对白段组，连续组至少相邻两段，短段≤20字 | 计数 | integer | volume · paragraphs | 1 | 篇幅或排版影响计数。 |
| max_short_para_run | 最长连续短段组 | 统计最长连续短段组，连续组至少相邻两段，短段≤20字 | 计数 | integer | volume · paragraphs | 1 | 篇幅或排版影响计数。 |
| lex_function | 虚词密度 | 虚词表最长优先匹配计数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| function.的 | 「的」频率 | 虚词表匹配「的」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.地 | 「地」频率 | 虚词表匹配「地」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.得 | 「得」频率 | 虚词表匹配「得」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.了 | 「了」频率 | 虚词表匹配「了」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.着 | 「着」频率 | 虚词表匹配「着」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.过 | 「过」频率 | 虚词表匹配「过」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.把 | 「把」频率 | 虚词表匹配「把」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.被 | 「被」频率 | 虚词表匹配「被」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.给 | 「给」频率 | 虚词表匹配「给」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.就 | 「就」频率 | 虚词表匹配「就」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.才 | 「才」频率 | 虚词表匹配「才」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.也 | 「也」频率 | 虚词表匹配「也」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.都 | 「都」频率 | 虚词表匹配「都」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.还 | 「还」频率 | 虚词表匹配「还」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.又 | 「又」频率 | 虚词表匹配「又」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.只 | 「只」频率 | 虚词表匹配「只」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| function.却 | 「却」频率 | 虚词表匹配「却」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| lex_personal | 人称代词密度 | 人称代词表最长优先匹配计数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| personal.我 | 「我」频率 | 人称代词表匹配「我」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| personal.你 | 「你」频率 | 人称代词表匹配「你」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| personal.他 | 「他」频率 | 人称代词表匹配「他」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| personal.她 | 「她」频率 | 人称代词表匹配「她」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| personal.我们 | 「我们」频率 | 人称代词表匹配「我们」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| personal.你们 | 「你们」频率 | 人称代词表匹配「你们」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| personal.他们 | 「他们」频率 | 人称代词表匹配「他们」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| personal.自己 | 「自己」频率 | 人称代词表匹配「自己」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| lex_deictic | 指示代词密度 | 指示代词表最长优先匹配计数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| deictic.这 | 「这」频率 | 指示代词表匹配「这」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| deictic.那 | 「那」频率 | 指示代词表匹配「那」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| deictic.这样 | 「这样」频率 | 指示代词表匹配「这样」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| deictic.那样 | 「那样」频率 | 指示代词表匹配「那样」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| deictic.这里 | 「这里」频率 | 指示代词表匹配「这里」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| deictic.那里 | 「那里」频率 | 指示代词表匹配「那里」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| lex_modal | 语气词密度 | 语气词表最长优先匹配计数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| modal.啊 | 「啊」频率 | 语气词表匹配「啊」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| modal.吗 | 「吗」频率 | 语气词表匹配「吗」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| modal.呢 | 「呢」频率 | 语气词表匹配「呢」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| modal.吧 | 「吧」频率 | 语气词表匹配「吧」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| modal.嘛 | 「嘛」频率 | 语气词表匹配「嘛」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| modal.呀 | 「呀」频率 | 语气词表匹配「呀」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| modal.呗 | 「呗」频率 | 语气词表匹配「呗」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| lex_conj | 连词密度 | 连词表最长优先匹配计数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| conj.因为 | 「因为」频率 | 连词表匹配「因为」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| conj.所以 | 「所以」频率 | 连词表匹配「所以」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| conj.但是 | 「但是」频率 | 连词表匹配「但是」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| conj.不过 | 「不过」频率 | 连词表匹配「不过」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| conj.可是 | 「可是」频率 | 连词表匹配「可是」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| conj.然而 | 「然而」频率 | 连词表匹配「然而」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| conj.如果 | 「如果」频率 | 连词表匹配「如果」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| conj.于是 | 「于是」频率 | 连词表匹配「于是」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| conj.直到 | 「直到」频率 | 连词表匹配「直到」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| lex_negative | 否定词密度 | 否定词表最长优先匹配计数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| negative.没 | 「没」频率 | 否定词表匹配「没」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| negative.不 | 「不」频率 | 否定词表匹配「不」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| negative.别 | 「别」频率 | 否定词表匹配「别」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| negative.没有 | 「没有」频率 | 否定词表匹配「没有」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| negative.不会 | 「不会」频率 | 否定词表匹配「不会」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| negative.不能 | 「不能」频率 | 否定词表匹配「不能」次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 180 | 规则匹配可能含歧义，需结合上下文。 |
| lex_colloquial | 口语标记密度 | 口语标记表最长优先匹配计数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| time_density | 时间表达密度 | 时间正则匹配次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| numeric_density | 数字表达密度 | 阿拉伯数值或带量词的汉字数值匹配次数 ÷ chars × 1000 | 次/千单位 | number | lexicon · chars | 100 | 规则匹配可能含歧义，需结合上下文。 |
| digit_share | 阿拉伯数字字符占比 | 十进制数字字符数 ÷ chars | 比例 | number | lexicon · chars | 100 | 依赖对应文本单元的划分。 |
| han_share | 汉字占实字比例 | 汉字数 ÷ chars | 比例 | number | lexicon · chars | 100 | 依赖对应文本单元的划分。 |
| char_ttr | 字符类型占比 | 不同的小写实字数 ÷ chars | 比例 | number | lexicon · chars | 60 | 篇幅越长通常越低，直接报告用于参考。 |
| bigram_ttr | 段内二元组类型占比 | 不同段内二元组数 ÷ bigrams | 比例 | number | lexicon · bigrams | 70 | 依赖对应文本单元的划分。 |
| mattr_64 | 局部字符丰富度 | 64 字窗口内不同实字数 ÷ 64，按每 16 字步进后求均值 | 比例 | number | lexicon · chars | 80 | 字符类型为词汇丰富度代理量，人名与篇幅仍会影响。 |
| repeated_bigram_share | 重复二元组位置占比 | 出现≥2次的二元组的全部出现次数 ÷ bigrams | 比例 | number | lexicon · bigrams | 100 | 主题词与篇幅会改变该值，直接报告用于参考。 |
| sentence_mean | 句长均值 | 句长序列的算术平均 | 字 | number | syntax · sentences | 5 | 正文实字，受分段或分句规则影响。 |
| sentence_median | 句长中位数 | 句长序列的50%分位 | 字 | number | syntax · sentences | 5 | 正文实字，受分段或分句规则影响。 |
| sentence_std | 句长标准差 | 句长序列的总体标准差 | 字 | number | syntax · sentences | 5 | 正文实字，受分段或分句规则影响。 |
| sentence_p90 | 句长90%分位数 | 句长序列的线性插值分位数 | 字 | number | syntax · sentences | 5 | 正文实字，受分段或分句规则影响。 |
| paragraph_mean | 段长均值 | 段长序列的算术平均 | 字 | number | paragraph · paragraphs | 5 | 正文实字，受分段或分句规则影响。 |
| paragraph_median | 段长中位数 | 段长序列的50%分位 | 字 | number | paragraph · paragraphs | 5 | 正文实字，受分段或分句规则影响。 |
| paragraph_std | 段长标准差 | 段长序列的总体标准差 | 字 | number | paragraph · paragraphs | 5 | 正文实字，受分段或分句规则影响。 |
| paragraph_p90 | 段长90%分位数 | 段长序列的线性插值分位数 | 字 | number | paragraph · paragraphs | 5 | 正文实字，受分段或分句规则影响。 |
| chapter_mean | 章长均值 | 章长序列的算术平均 | 字 | number | paragraph · chapters | 3 | 正文实字，受分段或分句规则影响。 |
| chapter_median | 章长中位数 | 章长序列的50%分位 | 字 | number | paragraph · chapters | 3 | 正文实字，受分段或分句规则影响。 |
| chapter_std | 章长标准差 | 章长序列的总体标准差 | 字 | number | paragraph · chapters | 3 | 正文实字，受分段或分句规则影响。 |
| chapter_p90 | 章长90%分位数 | 章长序列的线性插值分位数 | 字 | number | paragraph · chapters | 3 | 正文实字，受分段或分句规则影响。 |
| dialogue_mean | 对白长均值 | 对白长序列的算术平均 | 字 | number | dialogue · quotes | 3 | 正文实字，受分段或分句规则影响。 |
| dialogue_median | 对白长中位数 | 对白长序列的50%分位 | 字 | number | dialogue · quotes | 3 | 正文实字，受分段或分句规则影响。 |
| dialogue_std | 对白长标准差 | 对白长序列的总体标准差 | 字 | number | dialogue · quotes | 3 | 正文实字，受分段或分句规则影响。 |
| dialogue_p90 | 对白长90%分位数 | 对白长序列的线性插值分位数 | 字 | number | dialogue · quotes | 3 | 正文实字，受分段或分句规则影响。 |
| sentence_short | 1–8字句比例 | 1–8字句数 ÷ sentences | 比例 | number | syntax · sentences | 5 | 依赖对应文本单元的划分。 |
| sentence_medium | 9–20字句比例 | 9–20字句数 ÷ sentences | 比例 | number | syntax · sentences | 5 | 依赖对应文本单元的划分。 |
| sentence_long | 21–40字句比例 | 21–40字句数 ÷ sentences | 比例 | number | syntax · sentences | 5 | 依赖对应文本单元的划分。 |
| sentence_very_long | 41字以上句比例 | 41字以上句数 ÷ sentences | 比例 | number | syntax · sentences | 5 | 依赖对应文本单元的划分。 |
| sentence_question | 疑问句比例 | 疑问标点收尾的句数 ÷ sentences | 比例 | number | syntax · sentences | 6 | 依赖对应文本单元的划分。 |
| sentence_exclaim | 感叹句比例 | 感叹标点收尾的句数 ÷ sentences | 比例 | number | syntax · sentences | 6 | 依赖对应文本单元的划分。 |
| sentence_similar_run | 相邻句式近似率 | 句首同类、句尾同类且句长差≤4字的邻接对 ÷ sentence_pairs | 比例 | number | syntax · sentence_pairs | 6 | 表层口径，无法判定语义或修辞是否相同。 |
| sentence_abs_delta | 相邻句长平均变化 | 同段相邻句长的绝对差均值 | 字 | number | syntax · sentence_pairs | 5 | 句长变化受分句方式影响。 |
| syntax_turn | 转折标记 | 转折标记匹配次数 ÷ chars × 1000 | 次/千单位 | number | syntax · chars | 130 | 表面词形模板，可能混入同形词或漏收变体。 |
| syntax_passive | 被动格式标记 | 被动格式标记匹配次数 ÷ chars × 1000 | 次/千单位 | number | syntax · chars | 130 | 表面词形模板，可能混入同形词或漏收变体。 |
| syntax_disposal | 处置格式标记 | 处置格式标记匹配次数 ÷ chars × 1000 | 次/千单位 | number | syntax · chars | 130 | 表面词形模板，可能混入同形词或漏收变体。 |
| syntax_cause | 因果标记 | 因果标记匹配次数 ÷ chars × 1000 | 次/千单位 | number | syntax · chars | 130 | 表面词形模板，可能混入同形词或漏收变体。 |
| syntax_condition | 假设条件标记 | 假设条件标记匹配次数 ÷ chars × 1000 | 次/千单位 | number | syntax · chars | 130 | 表面词形模板，可能混入同形词或漏收变体。 |
| syntax_negation_contrast | 否定转折模板 | 否定转折模板匹配次数 ÷ chars × 1000 | 次/千单位 | number | syntax · chars | 130 | 表面词形模板，可能混入同形词或漏收变体。 |
| syntax_parallel | 并列格式标记 | 并列格式标记匹配次数 ÷ chars × 1000 | 次/千单位 | number | syntax · chars | 130 | 表面词形模板，可能混入同形词或漏收变体。 |
| syntax_existence | 存在或领有句首 | 存在或领有句首匹配次数 ÷ chars × 1000 | 次/千单位 | number | syntax · chars | 130 | 表面词形模板，可能混入同形词或漏收变体。 |
| punct_comma | 逗号密度 | 逗号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_period | 句号密度 | 句号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_question | 问号密度 | 问号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_exclamation | 叹号密度 | 叹号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_semicolon | 分号密度 | 分号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_colon | 冒号密度 | 冒号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_list_comma | 顿号密度 | 顿号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_ellipsis | 省略号密度 | 省略号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_dash | 破折号密度 | 破折号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_quote_curly | 弯引号密度 | 弯引号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_quote_cjk | 直角引号密度 | 直角引号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_quote_ascii | 半角双引号密度 | 半角双引号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_parentheses | 括号密度 | 括号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_book_title | 书名号密度 | 书名号匹配次数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| punct_combinations | 连续标点密度 | 连续至少两个标点的组数 ÷ chars × 1000 | 次/千单位 | number | punctuation · chars | 90 | 规则匹配可能含歧义，需结合上下文。 |
| single_sentence_para_share | 单句成段比例 | 恰有一句的段数 ÷ paragraphs | 比例 | number | paragraph · paragraphs | 4 | 依赖对应文本单元的划分。 |
| short_para_share | 短段比例 | ≤20字的段数 ÷ paragraphs | 比例 | number | paragraph · paragraphs | 4 | 依赖对应文本单元的划分。 |
| long_para_share | 长段比例 | ≥56字的段数 ÷ paragraphs | 比例 | number | paragraph · paragraphs | 4 | 依赖对应文本单元的划分。 |
| paragraph_length_switch | 相邻长短段切换率 | 相邻两段在20字临界值两侧的对数 ÷ paragraph_pairs | 比例 | number | paragraph · paragraph_pairs | 5 | 依赖对应文本单元的划分。 |
| paragraph_repeated_start | 相邻段落同起笔率 | 相邻两段前3实字相同的对数 ÷ paragraph_pairs | 比例 | number | paragraph · paragraph_pairs | 4 | 起笔相同也可能是有意反复。 |
| paragraph_abs_delta | 相邻段长平均变化 | 相邻段长绝对差均值 | 字 | number | paragraph · paragraph_pairs | 5 | 硬换行影响段落口径。 |
| dialogue_share | 对白字数占比 | 疑似对白实字数 ÷ chars | 比例 | number | dialogue · chars | 120 | 依赖对应文本单元的划分。 |
| dialogue_narration_ratio | 对白与旁白长度比 | 疑似对白字数 ÷ 旁白字数 | 倍 | number | dialogue · narration_chars | 25 | 纯对白时无分母。 |
| dialogue_standalone_share | 对白独立成段比例 | 仅引文或破折号对白的段数 ÷ paragraphs | 比例 | number | dialogue · paragraphs | 5 | 依赖对应文本单元的划分。 |
| dialogue_consecutive_share | 连着写对白的段落对比例 | 相邻两段均含对白的对数 ÷ paragraph_pairs | 比例 | number | dialogue · paragraph_pairs | 5 | 依赖对应文本单元的划分。 |
| dialogue_tag_density | 对白提示语密度 | 带冒号等边界的说话词匹配次数 ÷ chars × 1000 | 次/千单位 | number | dialogue · chars | 110 | 规则匹配可能含歧义，需结合上下文。 |
| dialogue_modal_density | 对白语气词密度 | 对白语气词次数 ÷ dialogue_chars × 1000 | 次/千单位 | number | dialogue · dialogue_chars | 30 | 规则匹配可能含歧义，需结合上下文。 |
| dialogue_punct_question | 对白问号密度 | 对白内问号次数 ÷ dialogue_chars × 1000 | 次/千单位 | number | dialogue · dialogue_chars | 50 | 规则匹配可能含歧义，需结合上下文。 |
| dialogue_punct_exclamation | 对白叹号密度 | 对白内叹号次数 ÷ dialogue_chars × 1000 | 次/千单位 | number | dialogue · dialogue_chars | 50 | 规则匹配可能含歧义，需结合上下文。 |
| dialogue_punct_ellipsis | 对白省略号密度 | 对白内省略号次数 ÷ dialogue_chars × 1000 | 次/千单位 | number | dialogue · dialogue_chars | 50 | 规则匹配可能含歧义，需结合上下文。 |
| dialogue_punct_comma | 对白逗号密度 | 对白内逗号次数 ÷ dialogue_chars × 1000 | 次/千单位 | number | dialogue · dialogue_chars | 50 | 规则匹配可能含歧义，需结合上下文。 |

## 分布

| 特征 ID | 名称 | 计算与误差来源 | 类型与单位 | 样本口径 | 最低样本 |
| --- | --- | --- | --- | --- | ---: |
| character_bigrams | 字符二元组 | 去标点的字符二元组，次数最高的 50 项，其余归入「其他」。受人名、题材与截断影响。 | 对象，值为非负整数次 | chars | 2 |
| character_trigrams | 字符三元组 | 去标点的字符三元组，次数最高的 50 项，其余归入「其他」。受人名、题材与截断影响。 | 对象，值为非负整数次 | chars | 3 |
| function_words | 高频虚词 | 虚词表最长优先非重叠匹配，按词计数，义项靠词表近似。 | 对象，值为非负整数次 | chars | 100 |
| sentence_length | 句长分布 | 1–8、9–20、21–40、41+ 字，按句计数。省略号可能把一句切成两句。 | 对象，值为非负整数次 | sentences | 5 |
| sentence_length_change | 相邻句长差 | 相邻句差值落入 ≤−12、−11 至 −1、0、1–11、≥12 字五档。跨段不相邻。 | 对象，值为非负整数次 | sentence_pairs | 6 |
| sentence_opening | 句首形式 | 对白引号、代词、转折或时间标记、其他，按优先顺序匹配一次。 | 对象，值为非负整数次 | sentences | 6 |
| sentence_ending | 句尾形式 | 疑问、感叹、省略、语气词、陈述或未闭合，按优先顺序计数。 | 对象，值为非负整数次 | sentences | 6 |
| punctuation_classes | 标点类型 | 对标点表的已知类别进行匹配，然后按类计数。 | 对象，值为非负整数次 | punctuation | 8 |
| punctuation_combinations | 标点组合 | 统计紧邻的两个或以上标点，报告次数最高的 24 项与其他。 | 对象，值为非负整数次 | punctuation | 8 |
| paragraph_length | 段长分布 | 1–20、21–55、56–100、101+ 字，按段计数。硬换行影响划分。 | 对象，值为非负整数次 | paragraphs | 5 |
| paragraph_opening | 段首形式 | 取每段首句形式。硬换行影响划分。 | 对象，值为非负整数次 | paragraphs | 6 |
| paragraph_ending | 段尾形式 | 取每段末句形式。硬换行影响划分。 | 对象，值为非负整数次 | paragraphs | 6 |
| chapter_length | 章长分布 | 1–500、501–1500、1501–3500、3501+ 字。标题识别影响样本。 | 对象，值为非负整数次 | chapters | 2 |
| dialogue_punctuation | 对白标点形式 | 在疑似对白引文内按标点类别计数，忽略引号外的说话标签。 | 对象，值为非负整数次 | dialogue_chars | 30 |
| dialogue_modal | 对白语气词 | 对白内按语气词词表最长优先匹配。句中同字可能为其他义项。 | 对象，值为非负整数次 | dialogue_chars | 30 |
| quote_styles | 引号形式 | 按配对的外层引号或行首对白破折号计数。可能含引用或内心独白。 | 对象，值为非负整数次 | quotes | 3 |

## 样本口径

| 名称 | 口径 |
| --- | --- |
| chars / dialogue_chars / narration_chars | 正文、疑似对白或旁白内的实字数 |
| sentences / sentence_pairs | 句号、疑问、叹号、省略和段尾边界分句，同段相邻句形成一对 |
| paragraphs / paragraph_pairs | 有实字的正文行，同场相邻段形成一对 |
| chapters / scenes | 有文本的章或场，普通 Markdown 一级及二级标题开章，场景标记、三级以上标题或分隔线分场 |
| quotes / punctuation / bigrams | 疑似对白引文数、已分类标点匹配总数、段内字符二元组位置数 |

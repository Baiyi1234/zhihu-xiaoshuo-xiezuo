# 两种比较和文风融合

用 [量化算法](scoring.md) 解释报告。核对 `language`、`narrative`、`content_similarity` 和 `literal_overlap` 各自的证据。

```bash
python scripts/compare_style.py --input novel.md --profile profiles/style_profile.json --output comparison_report.json
python scripts/compare_style.py --input a.md b.md c.md --output pairwise.json
python scripts/compare_style.py --profiles style-a.json style-b.json --output compare-profiles.json
```

多篇比较计算每对文本的双向指数和均值。临时单来源档案分数带暂估标记。要说明叙事结构与情节内容，先读各篇开篇、关键信息释放处、高潮与结尾，再按 [比较模板](../assets/narrative-comparison.template.json) 写入实际证据。若提供 `--narrative-analysis`，文本两两比较以文件名为双方键，篇对档案以文件名和档案 ID 为键，档案两两比较以两个档案 ID 为键。

可单独比较视角、人际利益、转折铺垫、场景节奏和结尾的手法。情节说明写人物做了什么、缘由和结果，以及相似点是否只是同题材。档案比较使用特征区间间距及来源指纹，共享哈希不能替代原文页或行号。

## 融合

```bash
python scripts/mix_profiles.py --profiles A/style_profile.json B/style_profile.json --weights 3 2 --config mix-config.json --name "短对白与缓叙事" --output mixed/style_profile.json
```

[MIX 配置模板](../assets/mix-config.template.json) 允许将词汇、句式、标点、段落、对白组，以及某个具体特征，指定给一份档案。用编号（从 1 开始）、唯一档案名或 ID 指定来源。语义五维分别选择，角色对白通常看 `characters`，叙事节奏与信息释放看 `narrative`，情绪、幽默和修饰看 `language`。同一套结构有冲突时优先遵循用户约定、核心事实与场景需求。综合区间有交集时按权重融合。缺乏交集时选优先成分，记录被选档案。语义维度沿用一套有证据的规则。跨维度冲突由 Work 看原有规则并写 `rule_decisions`，例如动作过桥由叙述完成，把省略留给当事人对话。

`creative_ranges` 可以指定人工创作范围及理由，报告保存原统计区间和调整。避免硬挤节奏、情绪或人物说话方式，要在具体篇章中复核。融合新建档案，保留原始档案及其来源。

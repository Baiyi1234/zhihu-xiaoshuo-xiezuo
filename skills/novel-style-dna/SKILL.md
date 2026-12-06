---
name: novel-style-dna
description: 为中文小说和知乎短篇学习文风、提取文风指纹、分析优秀参考作品、比较文章或档案、融合多种文风、按指定文风创作或改稿、检测偏差和实时控制写作。用本地 Python 测量句长、段落、对白等客观信号，并由当前模型做叙事分析、按段写作、局部修订、复测与版本归档。用于用户希望把参考文风做成可跨对话复用的档案，或要求在完成全文以前持续检测并修改小说的任务。
---

# 小说文风指纹学习与实时写作控制

在独立工作目录读写用户素材和正文。用 Python 3.10+ 从本技能目录调用 `scripts/` 中的脚本。路径带空格时加引号。工作目录保存用户产出，技能目录提供脚本、规范与示例。

## 路由

| 用户要做的事 | 模式 | 入口 |
| --- | --- | --- |
| 学习参考篇、提取可复用文风 | LEARN | `extract_style.py` → `build_profile.py` |
| 按档案写原创 | WRITE | `manage_versions.py init` → `incremental_check.py` |
| 依目标文风修改原稿 | REWRITE | `manage_versions.py init` → `detect_deviation.py` → 修订循环 |
| 查差异、标记段落 | CHECK | `compare_style.py` → `detect_deviation.py`，原稿只读 |
| 融合多个文风 | MIX | `mix_profiles.py` |
| 比较多篇原稿或多份档案 | COMPARE | `compare_style.py` |
| 从参考篇一路做到原创终稿 | AUTO | 依次完成 LEARN 和 WRITE，状态记为 AUTO |

依据用户目标自动选模式。只给了参考篇时先学习，被明确要求写作时才开始动笔。已有档案优先复用。恢复任务时先读 `session_state.json` 及最近报告，并运行 `manage_versions.py --session <工作目录> status`。

## 学习和比较

1. 使用用户自有、公版、已获授权或允许分析的正文。脚本支持 UTF-8 TXT、Markdown、DOCX 和目录，授权的其他文档或网页可先由 Work 提取成保留篇章与行号的 UTF-8 文本。保留来源清单。对真正缺失的用户输入再提出请求。
2. 运行 `extract_style.py --input <参考文件或目录> --output <指纹目录> --layout`。阅读源文和真实输出，按 [深层分析](references/deep_style_analysis.md) 为观察标注来源 ID、行号、样本覆盖和编辑置信度。
3. 保存 [语义分析 JSON](assets/semantic-analysis.template.json)，运行 `build_profile.py --input <指纹目录> --semantic-analysis <语义JSON> --output <档案目录>/style_profile.json`。交付档案及同时生成的四份说明。真人感、作者和生成来源由用户提供或按原文表达讨论，统计指数表达区间匹配。
4. CHECK/COMPARE 见 [比较与融合](references/comparison_and_mixing.md)。先读数值和原文位置，再写叙事结构与情节内容判断。MIX 对每个冲突的维度选择优先档案，解释创作偏好。理解低样本和规则局限时查 [量化算法](references/scoring.md) 与 [指标定义](references/feature_definitions.md)。

## 写作及修订

1. 读目标档案、用户大纲、人物档案、写作圣经。使用 [写作流程](references/writing_workflow.md) 初始化工作目录。REWRITE 先从用户原稿建立版本并按 [修订流程](references/revision_workflow.md) 做原稿诊断。
2. 作为 **Writer**，只完成当前自然场景或约 500–1000 字，立即保存 `current.md`。运行 `incremental_check.py`，读取报告中的 `delta`、实际指纹、窗口信号和段落锚点，再开写下一场。章节结束使用 `--chapter-complete latest`。按情节需要容许高于或低于示例区间的自然变化。
3. 作为 **Style Inspector**，结合统计和原文找出真正伤害阅读的句段。准备对应版本的精确补丁，调用 `manage_versions.py apply` 或在保存快照后直接改 `current.md`。语义问题按 [质量控制](references/quality_control.md) 行使编辑判断，需要可追踪时提交 `--editor-tasks`。
4. 作为 **Independent Editor**，重读修改前后和上下文。再次跑真实的 `incremental_check.py`、`validate_revision.py`，提交 [编辑意见](assets/editor-review.template.json)，核对剧情、声线、因果和原创性。登记接受，或登记拒绝后回滚并重新检测。默认每项三轮。三个角色由当前模型分阶段承担，可实际使用独立编辑任务时记录真实分工。
5. 完稿运行 `incremental_check.py --final`，核对全文、逐场与逐章报告，完成编辑终审后用 `manage_versions.py finalize` 生成 `final.md`。一起归档档案、原稿、改稿、质检与版本。文风指数仅为一种线索，交稿需通过原作信息和阅读质量检查。

跨对话复用档案 JSON。整项任务用 `manage_versions.py export` 导出，解压后从状态和正文恢复。素材权限、写作事实和工作文件须在新对话中可访问。命令、路径与故障恢复见 [中文使用说明](README.md)，完整执行证据见 [验收报告](TEST_REPORT.md)。

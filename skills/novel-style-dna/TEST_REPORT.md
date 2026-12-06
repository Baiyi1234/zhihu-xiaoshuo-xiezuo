# 实测验收报告

验收日期 2026 年 12 月 6 日。运行环境为 ChatGPT Work 的 Linux 执行环境，Python 3.12.16。核心命令以标准库运行。JSON Schema 专项检查使用环境中可用的 `jsonschema`。Windows 版本采用跨平台路径、UTF-8 和文件锁实现，本次实机验证范围为 Linux。

## A–H 验收

| 验收 | 实际结果 | 对应记录 |
| --- | --- | --- |
| A · 统计准确性 | 三段已知文本计算得 12 实字、3 句、平均句长 4、句长总体标准差 0.816497、对白 5 实字、问号 1 个。144 个标量与 16 分布均与指标字典对应 | [测试代码](tests/test_style_dna.py) |
| B · 风格区分 | 同一目标下，市井原创 86.170、抒情 42.221、纪实 47.771。抒情均句长 45.88 字，纪实时间密度 33.03 次/千字，提供了相似度差异的可查看原因 | [三种风格的实际数值](tests/demo/learn/three-style-results.json) |
| C · 风格学习 | 从 3 篇原创参考共 990 实字建立档案，融合 6 条有行号证据的观察，覆盖 5 个语义维度。档案置信度 0.3094，按规则标为暂定。建档和复现产物通过 JSON Schema 验证 | [示例档案](profiles/style_profile.json) · [学习报告](profiles/learning_report.md) · [编辑证据](tests/demo/learn/semantic.json) |
| D · 边写边查 | 《黑板另一面》先写第一场实跑检测，再改并复测。恢复后续写第二场并完成第二次增量检测，最后编辑终审。交稿 1011 实字 | [首场](tests/demo/write/reports/01-scene-one.json) · [首轮验证](tests/demo/write/reports/01-validation.json) · [第二场](tests/demo/write/reports/02-scene-two.json) · [第二轮验证](tests/demo/write/reports/02-validation.json) · [全文](tests/demo/write/final.md) |
| E · 已有原稿改写 | 《收车以前》执行定位、修改、复测、编辑接受及终稿归档。共同指标 43.579 → 91.790。四个选中任务均缩短与目标区间的距离 | [原稿](tests/demo/rewrite/original.md) · [任务](tests/demo/rewrite/reports/01-tasks.json) · [验证](tests/demo/rewrite/reports/01-validation.json) · [终稿](tests/demo/rewrite/final.md) |
| F · 原创性与内容保持 | 接受稿保留五个精确字样和三项情节事实，最长相同片段为 0。故意移除「搪瓷饭盒」且复用 52 字的负例被拒绝，随后恢复到接受版本并确认正文逐字节一致 | [接受审校](tests/demo/rewrite/reports/01-editor-review.json) · [拒绝证据](tests/demo/rewrite/reports/02-rejected-validation.json) · [回滚回执](tests/demo/rewrite/reports/02-rollback-result.json) |
| G · 任务恢复 | 关闭命令后重读状态，从已查过的第一章续写。独立自动测试另经应用补丁、拒绝过期补丁、按版本回滚、导出 ZIP、搬移、解压和新增章节，原章已完成状态仍在 | [恢复时状态](tests/demo/write/reports/02-resume-status.json) · [续写增量](tests/demo/write/reports/02-scene-two.json) |
| H · 技能兼容性 | `SKILL.md` 的 YAML、命名和引用验证通过，8 个命令入口均运行 `--help`，中文路径、TXT BOM、DOCX、错误退出码和 Schema 均经过验证。完成从 ZIP 解压后的全套测试及命令行入口检查 | [入口](SKILL.md) · [单元及集成测试](tests/test_style_dna.py) |

## 可重查的过程

- 第一场在只有 500 实字时检测。报告定位 `p000010` 的最长一句为 87 字。仅替换该段后的重新验证记录为 18 字，选中指标距区间的偏差从 46 降至 0，与人物动作和顺序一起通过审核。[定点验证](tests/demo/write/reports/01-validation.json)
- 第二场增量报告记录 18 个新增段、1 个邻接关系发生变化的旧段。工作流再提交两个对白语义改动，复测并逐条对照承诺给板、练字和第一单交易。全文检查最长相同片段为 0。[第二场增量](tests/demo/write/reports/02-scene-two.json) · [终稿检查](tests/demo/write/reports/03-full.json)
- 独立 Work 任务从技能入口进行了一次限定范围的改稿，只改《收车以前》第 7 行。共同指标提升 6.110，五条情节事实通过，其他长句保留在原段。这个任务发现初始化可预建保留清单，已补齐并纳入恢复测试。[独立任务摘录](tests/demo/rewrite/independent-check.json)

## 复现

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

20 个自动测试通过。主动写作、语义观察与编辑判断由本次 Work 模型分阶段完成，另有一个独立 Work 任务核验改稿流程。示例参考和故事均为本项目原创文本。表中匹配指数属于本档案的区间匹配结果。更广题材、大批样本和其他人群的实地表现需要独立验证。

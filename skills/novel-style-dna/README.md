# 小说文风指纹学习与实时写作控制

给 ChatGPT Work 的 Agent Skill。用几篇参考小说建立文风档案，再把它用于原创写作、改稿、查偏差或比较。边写边查会生成真实的统计报告和局部可复测任务。核心脚本使用 Python 3.10+ 标准库，可离线运行。

## 在 Work 中使用

在有原生上传入口的账户中，打开侧栏 **插件 → 技能 → 添加 → 从电脑上传**，提交压缩包，按界面完成扫描和安装。若已在个人技能中看到 **小说文风指纹学习与实时写作控制技能**，新建 Work 对话直接选用或点名调用。OpenAI 的账户和工作区功能有所不同。可访问其官方说明。[Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)

用工作区执行时，把压缩包放进 Work 项目，解压成 `novel-style-dna/`，让 Work 读取 `novel-style-dna/SKILL.md` 后执行。附件型用法需要会话能读取实际文件并运行 Python。可以把 ZIP 连同参考 TXT、Markdown 或 DOCX 上传到同一个 Work 对话。

> 使用 novel-style-dna。先学习我上传的三篇参考小说，建成可复用的文风档案。再按档案写约 1000 字原创短篇。每完成一场先保存正文并执行增量检测，遇到问题就在原文件局部改和复测。最后交正文、风格档案和检测记录。

> 使用 novel-style-dna 和我上传的 style_profile.json，检查这篇原稿。先告诉我具体句段和原因，保持原稿只读。

> 使用 novel-style-dna：按 A 档案的对白和 B 档案的叙事节奏融合一个新档案，然后修订当前稿。保留人物、事件顺序、关键数字和结尾。

## 文件导览

| 路径 | 内容 |
| --- | --- |
| [SKILL.md](SKILL.md) | Work 入口和七种工作模式 |
| [scripts](scripts/) | 提取、建档、比较、检测、复测、融合和版本控制 |
| [references](references/) | 指标公式、写作、改稿、深层提取、比较和质量核对 |
| [assets](assets/) | JSON Schema 和输入模板 |
| [profiles/style_profile.json](profiles/style_profile.json) | 三份原创测试文本建立的示例档案 |
| [tests/demo/write/final.md](tests/demo/write/final.md) | 写作时先检测再继续写的原创演示 |
| [tests/demo/rewrite/original.md](tests/demo/rewrite/original.md) | 改稿演示原文 |
| [tests/demo/rewrite/final.md](tests/demo/rewrite/final.md) | 改稿终版 |
| [TEST_REPORT.md](TEST_REPORT.md) | 实际运行结果、证据位置和验证范围 |

## 命令和恢复

```bash
python scripts/extract_style.py --input tests/fixtures/references/conversational --output scratch/fingerprints --layout
python scripts/build_profile.py --input scratch/fingerprints --semantic-analysis tests/demo/learn/semantic.json --output scratch/profile/style_profile.json
python scripts/compare_style.py --input tests/demo/write/final.md --profile scratch/profile/style_profile.json --output scratch/comparison.json
python -m unittest discover -s tests -p 'test_*.py' -v
```

在 Linux 或 macOS 上若命令名为 `python3`，用它代替 `python`。每个入口脚本都提供 `--help`。正常保存报告退出码为 0，输入或文件错误为 2。`validate_revision.py --require-accept` 在报告判定为拒绝或待编辑时退出 1。

跨对话写作时，将自己的 `style_profile.json` 随材料交给新对话。需要继续上一段时，交上一个任务导出的会话 ZIP，并让 Work 读取 `session_state.json` 后接着写。同一任务把工作区正文、档案、版本和报告一起保留。用户提供的版权许可和文件可见性要能随工作移交。

版本 1.0.0。入口遵循 Agent Skills 目录与 YAML 元数据规范。[Agent Skills 规范](https://agentskills.io/specification)

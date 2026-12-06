# novel-style-dna 中文使用说明

在 ChatGPT Work 学习中文小说的句长、对白、段落和叙事手法，做成可复用的 `style_profile.json`。写作过程中，技能会保存每场正文、运行增量检测、定位偏差、修订并复测。当前版本提供 7 种模式、144 项数值指标和 16 组分布。

[下载技能 ZIP](novel-style-dna.zip) · [技能源码与命令参考](novel-style-dna/README.md) · [写作和改稿实测](novel-style-dna/TEST_REPORT.md)

## 1. 打开技能

- **已经安装**。新建 Work 对话，选用「小说文风指纹学习与实时写作控制技能」，或在消息里点名 `novel-style-dna`。
- **从 ZIP 安装**。在提供原生上传入口的账户中，打开 **插件 → 技能 → 添加 → 从电脑上传**，选择 ZIP。这个入口按账户和工作区设置开放。
- **在工作区直接运行**。把 ZIP、小说参考和写作资料上传到同一 Work 对话，让 Work 解压并读取 `novel-style-dna/SKILL.md`。这条路径需要工作区能读取文件及运行 Python 3.10 或以上版本，脚本用标准库。

## 2. 接到现有写作流程

开写前读本仓库的[写作格式标准](../01知乎写作要求与格式标准/知乎短篇小说写作要求与格式标准.md)和[写作圣经](../写作圣经/知乎悬疑短篇AI写作圣经.md)。如果 Work 已连接当前仓库，可以指定仓库和篇目读取。也可以上传对应文件。

| 阶段 | 输入 | 希望 Work 交回的内容 |
| --- | --- | --- |
| 建档 | 有权使用的参考小说，最好有几篇风格相近的完整作品 | 风格档案 `style_profile.json`、来源记录和风格规则 |
| 02 整理思路与完成写作 | 档案、选题、构思大纲、人物设定和写作圣经 | 新的正文草稿、逐场检测结果和版本状态 |
| 03 优化文章与提交朱雀审核 | 02 的原稿、目标档案、须保留的情节和伏笔 | 按段定位的诊断、修改稿、修改前后对照和复测记录 |

其中 02、03 对应[写作工作台每篇小说的阶段目录](../02写作工作台/)。文风匹配分用来看当前文字与档案的距离。改稿时同时对照人物动机、时间线和伏笔，遇到有明确叙事作用的偏差可以保留。

### 文风学习与原创写作提示

> 使用 novel-style-dna。先读上传的参考小说、本篇大纲和仓库的写作要求，建立 style_profile.json。按档案写约 1000 字原创短篇。每完成一场或约 500–1000 字，先保存 current.md 并实际运行增量检测。根据报告局部修订，复测通过再写下一场。最后交 final.md、档案和检测记录。

### 原稿诊断与改稿提示

> 使用 novel-style-dna，读取我上传的 style_profile.json 和原稿。先保存原稿版本，按句段定位节奏、对白和解释性文字的问题。优先改影响阅读的几处，保留人物关系、情节顺序、关键数字和结尾。把修改落实到文件，重新检测并核对前后差异，最后交可提交到 03 阶段的 Markdown 改稿和复测结果。

只想看诊断时，指定 `CHECK`。比较多篇用 `COMPARE`，融合多个档案用 `MIX`。从建档一路完成原创稿，可以指定 `AUTO`。

## 3. 换对话继续

- **复用文风**。给新对话 `style_profile.json`，再给新一篇的构思和人物设定。
- **接着写同一篇**。让 Work 导出任务 ZIP。在新对话解压后读取 `session_state.json`、`current.md` 和最近一份报告，从上次完成的场景接下去。
- **查看实际示例**。[写作终稿](novel-style-dna/tests/demo/write/final.md)保留两场增量检测，[改稿前](novel-style-dna/tests/demo/rewrite/original.md)与[改稿后](novel-style-dna/tests/demo/rewrite/final.md)可以逐段对照。[示例风格档案](novel-style-dna/profiles/style_profile.json)来自三篇原创测试语料，适合演示流程。正式项目可用自己的参考小说重新建档。

## 4. 本地跑一次示例

从仓库根目录开始。Windows 的 PowerShell 可直接复制，Linux 或 macOS 如果命令名是 `python3`，用它替换 `python`。

```bash
cd skills/novel-style-dna
python scripts/extract_style.py --input tests/fixtures/references/conversational --output scratch/fingerprints --layout
python scripts/build_profile.py --input scratch/fingerprints --semantic-analysis tests/demo/learn/semantic.json --output scratch/profile/style_profile.json
python scripts/compare_style.py --input tests/demo/write/final.md --profile scratch/profile/style_profile.json --output scratch/comparison.json
```

运行后可打开 `scratch/profile/style_profile.json` 和 `scratch/comparison.json`。要实际写作或改稿，按[写作流程](novel-style-dna/references/writing_workflow.md)和[修订流程](novel-style-dna/references/revision_workflow.md)继续。

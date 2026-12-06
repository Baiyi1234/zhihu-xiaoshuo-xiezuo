# 现场写作和任务恢复

先用 Python 命令建立独立工作目录。下列命令从技能根目录运行，`job` 代表独立的工作目录。Work 应主动执行命令并继续写作。已有中文文件名和带空格路径请加引号。

```bash
python scripts/manage_versions.py --session job init --mode WRITE --profile profiles/style_profile.json
```

把用户的大纲、人物卡和写作约定放进 `story_outline.md`、`character_profiles.md`、`writing_bible.md`。用 [保留事实模板](../assets/preserve.template.json) 填写初始化生成的空保留清单，记录精确保留的文字和可用情节复核的事实。AUTO 的初始化选择 `--mode AUTO`。AUTO 先学习，再产出原创梗概、场景顺序和人物利益，随后进入写作循环。

## 循环

1. 写一场，追加到 `job/current.md`。以场景或 500–1000 中文实字为一次写作增量。短篇可拆成几个自然的动作段组，到首批结束就检测。
2. 运行检测，再读 `delta`、`checked_fingerprint`、`scopes` 和 `tasks`。找出偏差的段号和影响。三五句短样本只用有样本支持的指标。结合角色、要办的事和场景例外判断。
3. 需要修改时，按 [修订流程](revision_workflow.md) 保存针对当前版本的补丁、修改正文、再检测、验证和登记。部分剧情尚未写到时，修订报告只检查已经进入正文的精确文字和情节事实。全篇终审再用完整事实表。
4. 继续下一场。新报告写到不同的路径。每章最后一批用 `--chapter-complete latest`，也可给出明确章节 ID。对话、独白、说明或过场可有不同节奏，记录有意偏离的目的。

```bash
python scripts/incremental_check.py --input job/current.md --profile job/style_profile.json --state job/session_state.json --output job/reports/01-increment.json --preserve job/preserve.json
python scripts/incremental_check.py --input job/current.md --profile job/style_profile.json --state job/session_state.json --output job/reports/02-chapter.json --chapter-complete latest --preserve job/preserve.json
```

状态记录最新已检版本、段落锚点、下一段号、已完成章节、当前段、任务列表和实际修订轮次。检查受新增、编辑、删除或相邻关系变化影响的段落。保留基于场景和窗口的定位证据。调换目标档案时重新检测全篇，已归档的旧报告仍可查看。

## 交稿和继续

```bash
python scripts/incremental_check.py --input job/current.md --profile job/style_profile.json --state job/session_state.json --output job/reports/final-check.json --final --preserve job/preserve.json
python scripts/manage_versions.py --session job finalize --review job/reports/final-editor-review.json
python scripts/manage_versions.py --session job export --output job-session.zip
```

提交 [终审模板](../assets/final-review.template.json) 前，阅读全篇并列出尚有偏差但对叙事有作用的段、保留的事实及原创性判断。`finalize` 校验全文报告、终审和正文版本相符，另存 `final.md`。如需长时工作，定期导出会话并确保下一对话能读取。导出包含约定的正文、档案、状态、报告、差异和快照。额外素材可在对应对话重新提供。

恢复时解压同一工作目录，先运行 `python scripts/manage_versions.py --session job status`。确认磁盘版本、已检版本、上次报告和未完成任务。从最后完成的场景接着写。磁盘版本较新时先保存快照并重新检测。相对路径在文件整体搬移后仍可使用，指向目录外的素材须在新环境重新提供。

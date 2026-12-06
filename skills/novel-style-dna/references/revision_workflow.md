# 从现有小说到定点改稿

## 保存原稿和诊断

```bash
python scripts/manage_versions.py --session job init --mode REWRITE --source manuscript.md --profile path/to/style_profile.json
python scripts/incremental_check.py --input job/current.md --profile job/style_profile.json --state job/session_state.json --output job/reports/before-increment.json
python scripts/compare_style.py --input job/current.md --profile job/style_profile.json --output job/reports/before-comparison.json
python scripts/detect_deviation.py --input job/current.md --profile job/style_profile.json --state job/session_state.json --preserve job/preserve.json --output job/reports/revision-tasks.json
```

读取用户要求，保存 `preserve.json`。核对原稿的核心故事、人物身份和关系、已发生事件、关键时间、行为动机、伏笔和下文依赖。定位前后两段、行号、句范围、段落 ID、正文版本和段落原文哈希。优先处理情绪解释重复、背景硬塞、声音相近或明显的机械句式。统计权重低的边缘偏差可以保留，记录贴合当前场景的原因。

语义任务用 [编辑任务模板](../assets/editor-tasks.template.json) 填写。现场从同一版报告复制锚点，以 `detect_deviation.py --editor-tasks ...` 或 `incremental_check.py --editor-tasks ...` 加入报告。对白过于相似、隐瞒信息的方式和叙述视角需要这种编辑证据。

## 写补丁和核验

读相邻上下文，准备 [修改补丁](../assets/patch.template.json) 中的 `document_version`、`paragraph_id`、`original_text_hash` 和 `replacement`。一段换多段可在替换文本使用换行。版本和段落哈希共同确认文本位置。补丁应用留有修改前后快照及统一差异。直接编辑正文时先用 `snapshot` 存改前版本，再保存改后版本和差异。

```bash
python scripts/manage_versions.py --session job apply --edits job/revisions/patch.json
python scripts/incremental_check.py --input job/current.md --profile job/style_profile.json --state job/session_state.json --output job/reports/recheck.json --preserve job/preserve.json
python scripts/validate_revision.py --before job/original.md --after job/current.md --profile job/style_profile.json --tasks job/reports/revision-tasks.json --task-id TASK_ID --preserve job/preserve.json --editor-review job/reports/editor-review.json --diff job/revisions/change.diff --output job/reports/validation.json
```

第一轮可把 `original.md` 当作改前稿，后续传补丁回执 `before_version` 对应的 `versions/v-*.md`。用 [编辑意见模板](../assets/editor-review.template.json) 填写实际前后哈希、质量、原创性和逐条事实。`semantic_improvement` 用于有清晰语义证据的改善，按实际判断填写。技术上用正文复测、共同可计分特征和定点差异支持审核。阅读质量、事实或原创性不通过就拒绝。仅自动测量时返回 `needs_editor`。

```bash
python scripts/manage_versions.py --session job review --validation job/reports/validation.json --decision accept
python scripts/manage_versions.py --session job review --validation job/reports/validation.json --decision reject --notes "原因写在这里"
python scripts/manage_versions.py --session job rollback --version SHA_BEFORE --expect-version SHA_CANDIDATE
```

接受和拒绝是两条动作分支。拒绝登记后恢复原版本并再检测。默认每项最多三轮。达到上限、需要全章改动、违背剧情或无法改善读感时停止该项修订，说明该段的限制，接着处理其他优先问题。最后按 [写作流程](writing_workflow.md) 做全文检测与归档。

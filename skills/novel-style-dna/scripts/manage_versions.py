#!/usr/bin/env python3
"""Initialize, patch, review, roll back, finalize, and export a private writing session."""

import argparse
import json
import tempfile
from difflib import unified_diff
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from common import ALGORITHM_VERSION, MODES, InputError, command, distinct_output, object_json, session_lock, sha, write_json, write_text
from deviations import preservation
from document import parse, read_source
from profile_model import array, load_profile, obj, text
from session import initial_state, load_state, relative_ref, snapshot, version_path


def remember(root, state, body, reason):
    digest, path = snapshot(root, body)
    state["versions"].setdefault(digest, {"path": relative_ref(path, root), "reason": reason})
    return digest


def _load_body(root, digest):
    path = version_path(root, digest)
    body = read_source(path)
    if sha(body) != digest:
        raise InputError("指定快照与版本哈希不一致")
    return body


def initialize(args, state_path, current):
    if state_path.exists():
        raise InputError("工作目录已有会话，请使用 status 继续")
    if args.mode == "REWRITE" and args.source is None:
        raise InputError("REWRITE 初始化需要 --source 原稿")
    original = read_source(args.source) if args.source else ""
    if args.mode == "REWRITE" and not parse(original).paragraphs:
        raise InputError("原稿没有可修订的正文")
    profile = load_profile(args.profile) if args.profile else None
    state = initial_state(args.mode, profile["profile_id"] if profile else None)
    output_profile = args.session / "style_profile.json"
    if profile and output_profile.exists() and load_profile(output_profile) != profile:
        raise InputError("工作目录已有不同的文风档案")
    for path in (args.session / "original.md", current):
        if path.exists() and read_source(path) != original:
            raise InputError(f"工作目录里有不同内容：{path.name}")
    for directory in ("reports", "revisions", "versions"):
        (args.session / directory).mkdir(exist_ok=True)
    if profile:
        write_json(output_profile, profile)
    preserve_file = args.session / "preserve.json"
    if not preserve_file.exists():
        write_json(preserve_file, {"must_include": [], "plot_facts": []})
    write_text(args.session / "original.md", original)
    write_text(current, original)
    state["current_version"] = remember(args.session, state, original, "original")
    state["original_version"] = state["current_version"]
    return state, {"original_version": state["current_version"]}


def patch(args, state, body, current):
    patch_file = object_json(args.edits)
    doc = parse(body, state["paragraphs"], state["next_paragraph_id"])
    if patch_file.get("document_version") != doc.version:
        raise InputError("修改目标已变更，请对当前正文重新定位")
    paragraphs = {row.id: row for row in doc.paragraphs}
    edits = {}
    for row in array(patch_file.get("edits"), "edits"):
        obj(row, "补丁条目")
        ident = text(row.get("paragraph_id"), "paragraph_id")
        paragraph = paragraphs.get(ident)
        if not paragraph or paragraph.digest != row.get("original_text_hash") or ident in edits:
            raise InputError(f"段落锚点不再有效或被重复使用：{ident}")
        replacement = row.get("replacement")
        if not isinstance(replacement, str):
            raise InputError("replacement 应为字符串")
        edits[ident] = (paragraph, replacement.replace("\r\n", "\n").replace("\r", "\n").strip())
    if not edits:
        raise InputError("需要至少一条局部修改")
    revised = body
    for paragraph, replacement in sorted(edits.values(), key=lambda row: row[0].start, reverse=True):
        revised = revised[:paragraph.start] + replacement + revised[paragraph.end:]
    if body == revised or not parse(revised).paragraphs:
        raise InputError("请提供实际改变且留有正文的修改")
    before = remember(args.session, state, body, "before_patch")
    after = remember(args.session, state, revised, "candidate_patch")
    diff = unified_diff(body.splitlines(), revised.splitlines(), "before", "after", lineterm="")
    diff_path = args.session / "revisions" / f"{before[:10]}-{after[:10]}.diff"
    write_text(diff_path, "\n".join(diff) + "\n")
    if read_source(current) != body:
        raise InputError("正文已被更新，请重新定位后再应用补丁")
    write_text(current, revised)
    state["current_version"] = after
    return {"before_version": before, "after_version": after, "diff": relative_ref(diff_path, args.session)}


def review(args, state, body):
    validation = object_json(args.validation)
    digest = sha(body)
    if validation.get("kind") != "revision_validation" or validation.get("algorithm_version") != ALGORITHM_VERSION:
        raise InputError("请输入 validate_revision.py 的复测结果")
    if validation.get("after_version") != digest or validation.get("profile_id") != state["profile_id"]:
        raise InputError("当前正文或档案与复测报告不匹配")
    if state["checked_version"] != digest:
        raise InputError("先对当前候选稿运行增量复测")
    if args.decision == "accept" and validation.get("decision") != "accept":
        raise InputError("只有复测和编辑两者通过的修改可以登记为接受")
    if args.decision == "reject" and not args.notes.strip():
        raise InputError("请记录拒绝修改的原因")
    _load_body(args.session, validation.get("before_version"))
    rows = array(obj(validation.get("language"), "language").get("selected_tasks"), "selected_tasks")
    checked = {row["task_id"]: row for row in rows}
    tasks = list(dict.fromkeys(args.task_id or list(checked)))
    for task_id in tasks:
        if task_id not in checked:
            raise InputError(f"复测报告没有该任务：{task_id}")
    key = (validation["before_version"], digest, args.decision, tasks)
    for record in state["revision_history"]:
        if key == (record["before_version"], record["after_version"], record["decision"], record["tasks"]):
            return record
    if any(state["revision_rounds"].get(task_id, 0) >= args.max_rounds for task_id in tasks):
        raise InputError("任务已达到修改轮次上限")
    record = {"before_version": validation["before_version"], "after_version": digest,
              "decision": args.decision, "tasks": tasks, "notes": args.notes or validation["editor"]["notes"],
              "validation": relative_ref(args.validation, args.session)}
    state["revision_history"].append(record)
    for task_id in tasks:
        state["revision_rounds"][task_id] = state["revision_rounds"].get(task_id, 0) + 1
        if args.decision == "accept":
            state["completed_revision_tasks"].append({"task_id": task_id, "decision": "accept",
                "original_text_hash": checked[task_id]["original_text_hash"], "version": digest})
    if args.decision == "accept":
        state["pending_revision_tasks"] = [task for task in state["pending_revision_tasks"]
                                           if task["task_id"] not in tasks]
    return record


def rollback(args, state, body, current):
    if args.expect_version and args.expect_version != sha(body):
        raise InputError("当前稿件已改变，请重新核对要恢复的版本")
    restored = _load_body(args.session, args.version)
    origin = remember(args.session, state, body, "before_rollback")
    if read_source(current) != body:
        raise InputError("正文已被更新，请重新查看状态")
    write_text(current, restored)
    state["current_version"] = args.version
    return {"before_version": origin, "restored_version": args.version}


def finalize(args, state, body):
    version = sha(body)
    assessment = object_json(args.review)
    report = state.get("last_report") or {}
    report_path = args.session / report.get("path", "reports/unknown")
    if report.get("phase") != "final" or report.get("version") != version:
        raise InputError("交稿前对当前稿运行 --final 全文检查")
    full_report = object_json(report_path)
    if full_report.get("phase") != "final" or full_report.get("document_version") != version:
        raise InputError("全文报告的文件内容与会话状态不一致")
    if assessment.get("document_version") != version or assessment.get("quality") != "pass":
        raise InputError("交稿需要当前正文通过编辑终审")
    if assessment.get("originality") != "pass" or assessment.get("content_preservation") != "pass":
        raise InputError("交稿需要完成原创性与内容保持检查")
    text(assessment.get("notes"), "终审 notes")
    protected = args.session / "preserve.json"
    if protected.is_file():
        required = preservation(object_json(protected))["must_include"]
        if any(phrase not in body for phrase in required):
            raise InputError("终稿缺少要求精确保留的文字")
    output = args.session / "final.md"
    write_text(output, body)
    remember(args.session, state, body, "final")
    state["final_version"] = version
    state["final_review"] = relative_ref(args.review, args.session)
    return {"final_version": version, "path": relative_ref(output, args.session)}


def export(args):
    session, output = args.session.resolve(), args.output.resolve()
    if output.is_relative_to(session):
        raise InputError("导出 ZIP 保存到会话目录外")
    allowed = {"reports", "revisions", "versions"}
    root_files = {"original.md", "current.md", "final.md", "style_profile.json", "story_outline.md",
                  "character_profiles.md", "session_state.json", "preserve.json", "writing_bible.md", "editor_review.json"}
    files = []
    for path in sorted(session.rglob("*")):
        relative = path.relative_to(session)
        if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(session):
            if relative.parts[0] in allowed or relative.as_posix() in root_files:
                files.append((path, relative))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
            for path, relative in files:
                archive.write(path, (Path(session.name) / relative).as_posix())
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return {"path": str(output), "files": len(files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path, required=True, help="独立写作目录")
    commands = parser.add_subparsers(dest="action", required=True)
    init = commands.add_parser("init", help="保存原稿并创建状态")
    init.add_argument("--mode", choices=MODES, required=True)
    init.add_argument("--source", type=Path)
    init.add_argument("--profile", type=Path)
    commands.add_parser("status", help="显示当前版本、待办与恢复信息")
    snap = commands.add_parser("snapshot", help="保存磁盘上的当前稿")
    snap.add_argument("--reason", default="manual_snapshot")
    apply = commands.add_parser("apply", help="安全应用带段落锚点的 GPT 修改")
    apply.add_argument("--edits", type=Path, required=True)
    confirm = commands.add_parser("review", help="登记一次修订的接受或拒绝")
    confirm.add_argument("--validation", type=Path, required=True)
    confirm.add_argument("--decision", choices=("accept", "reject"), required=True)
    confirm.add_argument("--task-id", action="append", default=[])
    confirm.add_argument("--notes", default="")
    confirm.add_argument("--max-rounds", type=int, default=3)
    back = commands.add_parser("rollback", help="恢复指定快照并保留回滚前的稿件")
    back.add_argument("--version", required=True)
    back.add_argument("--expect-version")
    final = commands.add_parser("finalize", help="归档通过全稿检查和编辑审核的正文")
    final.add_argument("--review", type=Path, required=True)
    package = commands.add_parser("export", help="导出可恢复的写作会话 ZIP")
    package.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.action != "init" and not args.session.is_dir():
        raise InputError("写作目录不存在")
    state_path = args.session / "session_state.json"
    current = args.session / "current.md"
    with session_lock(args.session):
        if args.action == "init":
            state, result = initialize(args, state_path, current)
        else:
            state = load_state(state_path)
            body = read_source(current)
            if args.action == "status":
                result = {**state, "disk_version": sha(body),
                          "needs_recheck": state["checked_version"] != sha(body)}
                result.pop("paragraphs")
            elif args.action == "apply":
                result = patch(args, state, body, current)
            elif args.action == "snapshot":
                version = remember(args.session, state, body, args.reason)
                state["current_version"] = version
                result = {"document_version": version, "path": state["versions"][version]["path"]}
            elif args.action == "review":
                if args.max_rounds <= 0:
                    raise InputError("修改轮次至少为 1")
                result = review(args, state, body)
            elif args.action == "rollback":
                result = rollback(args, state, body, current)
            elif args.action == "finalize":
                result = finalize(args, state, body)
            else:
                distinct_output(args.output, current, state_path)
                result = export(args)
        if args.action not in {"status", "export"}:
            write_json(state_path, state)
        print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    raise SystemExit(command(main))

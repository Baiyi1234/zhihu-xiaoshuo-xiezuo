#!/usr/bin/env python3
"""Check an appended or edited draft, maintain anchors, and persist resumable state."""

import argparse
from pathlib import Path

from common import MODES, InputError, canonical_sha, command, distinct_output, object_json, session_lock, write_json
from deviations import locate
from document import parse, read_source
from metrics import measure
from profile_model import array, load_profile
from scoring import manuscript_report
from session import initial_state, load_state, relative_ref


def _adjacency(rows):
    return {row["paragraph_id"]: (
                row["original_text_hash"], row.get("chapter_id"), row.get("scene_id"),
                rows[i - 1]["paragraph_id"] if i else None,
                rows[i + 1]["paragraph_id"] if i + 1 < len(rows) else None)
            for i, row in enumerate(rows)}


def changes(previous, current):
    before, now = _adjacency(previous), _adjacency(current)
    ids = now.keys()
    added = [key for key in ids if key not in before]
    edited = [key for key in ids if key in before and before[key][0] != now[key][0]]
    recontextualized = [key for key in ids if key in before and before[key][1:] != now[key][1:]]
    removed = [key for key in before if key not in now]
    active = set(added + edited + recontextualized)
    for i, row in enumerate(current):
        if row["paragraph_id"] in edited:
            active.update(item["paragraph_id"] for item in current[max(0, i - 1):i + 2])
    return {"added": added, "edited": edited, "removed": removed,
            "recontextualized": recontextualized, "active": [key for key in ids if key in active]}


def run(args):
    inputs = [args.input, args.profile, args.preserve, args.editor_tasks]
    distinct_output(args.output, *inputs, args.state)
    distinct_output(args.state, *inputs)
    profile = load_profile(args.profile)
    signature = canonical_sha(profile)
    reviews = array(object_json(args.editor_tasks).get("tasks", []), "tasks") if args.editor_tasks else []
    with session_lock(args.state.parent):
        state = load_state(args.state) if args.state.exists() else initial_state(args.mode or "WRITE")
        if args.mode:
            state["mode"] = args.mode
        switched = state.get("profile_signature") != signature
        if switched and state.get("profile_id") not in {None, profile["profile_id"]}:
            state["pending_revision_tasks"] = []
            state["revision_rounds"] = {}
        doc = parse(read_source(args.input), state["paragraphs"], state["next_paragraph_id"])
        if not doc.paragraphs:
            raise InputError("先保存一批有正文的段落再检测")
        layout = doc.layout()["paragraphs"]
        delta = changes(state["paragraphs"], layout)
        active = set(delta["active"])
        chapter = doc.paragraphs[-1].chapter if args.chapter_complete == "latest" else args.chapter_complete
        if chapter:
            chapter_ids = {row.id for row in doc.paragraphs if row.chapter == chapter}
            if not chapter_ids:
                raise InputError(f"找不到有正文的章节：{chapter}")
            active.update(chapter_ids)
        if args.final or switched:
            active.update(row.id for row in doc.paragraphs)
        active.update(row.get("paragraph_id") for row in reviews if isinstance(row, dict) and isinstance(row.get("paragraph_id"), str))
        located = locate(doc, profile, active, args.window_size, args.limit,
                         object_json(args.preserve) if args.preserve else None, reviews,
                         complete_chapter=None if args.final else chapter, full=args.final)
        affected = [row for row in doc.paragraphs if row.id in active]
        measurement = measure(affected, include_channels=False, include_ngrams=False)
        report = {
            **located, "kind": "incremental_report", "phase": "final" if args.final else "chapter" if chapter else "increment",
            "delta": delta, "profile_changed": switched, "checked_paragraph_ids": [row.id for row in affected],
            "checked_fingerprint": measurement.fingerprint(),
        }
        if args.final:
            report["full_comparison"] = manuscript_report(doc, profile)
        if chapter and chapter not in state["completed_chapters"]:
            state["completed_chapters"].append(chapter)
        check_ids = set(delta["removed"]) | active
        pending = {item["task_id"]: item for item in state["pending_revision_tasks"]
                   if item["paragraph_id"] not in check_ids}
        completed = state["completed_revision_tasks"]
        for task in located["tasks"]:
            resolved = any(record["task_id"] == task["task_id"]
                           and record.get("original_text_hash") == task["original_text_hash"]
                           and record["decision"] in {"accept", "defer"} for record in completed)
            task["revision_rounds"] = state["revision_rounds"].get(task["task_id"], 0)
            task["status"] = ("resolved" if resolved else "round_limit" if task["revision_rounds"] >= args.max_rounds
                              else "pending")
            if task["status"] == "pending":
                pending[task["task_id"]] = {key: task[key] for key in
                    ("task_id", "paragraph_id", "original_text_hash", "deviation_type", "severity", "document_version")}
        state.update(
            profile_id=profile["profile_id"], profile_signature=signature,
            current_version=doc.version, checked_version=doc.version, paragraphs=layout,
            next_paragraph_id=doc.next_id, active_paragraph=affected[-1].id if affected else state["active_paragraph"],
            pending_revision_tasks=list(pending.values()),
            last_report={"path": relative_ref(args.output, args.state.parent), "phase": report["phase"],
                         "version": doc.version, "localized_tasks": len(located["tasks"]),
                         "checked_paragraphs": len(affected)},
        )
        if read_source(args.input) != doc.text:
            raise InputError("正文在检测时发生变化，请按当前版本重测")
        write_json(args.output, report)
        write_json(args.state, state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--preserve", type=Path)
    parser.add_argument("--editor-tasks", type=Path)
    parser.add_argument("--window-size", type=int, default=5)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--max-rounds", type=int, default=3)
    parser.add_argument("--chapter-complete", metavar="ID|latest")
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    if args.max_rounds < 1:
        raise InputError("修改轮次至少为 1")
    run(args)


if __name__ == "__main__":
    raise SystemExit(command(main))

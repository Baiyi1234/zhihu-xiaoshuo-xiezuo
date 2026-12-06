#!/usr/bin/env python3
"""Recompute fingerprints after a patch and verify the editorial acceptance gates."""

import argparse
from difflib import unified_diff
from pathlib import Path

from common import ALGORITHM_VERSION, InputError, command, distinct_output, object_json, write_json, write_text
from deviations import preservation
from document import body_chars, parse, plain, read_source, sentences
from metrics import measure
from overlap import COPY_WIDTH, scan_overlap
from profile_model import array, load_profile, obj, text
from scoring import index, quantitative
from session import HASH_PATTERN, PARAGRAPH_PATTERN


def _shared_shift(before, after, provisional):
    rows = []
    for kind in ("numeric", "categorical"):
        left, right = before[kind], after[kind]
        rows.extend((left[key], right[key]) for key in left
                    if key in right and left[key]["status"] == right[key]["status"] == "measured")
    a = index(({**left, "reliability": min(left["reliability"], right["reliability"])}
               for left, right in rows), before["index"]["chars"], provisional)
    b = index(({**right, "reliability": min(left["reliability"], right["reliability"])}
               for left, right in rows), after["index"]["chars"], provisional)
    delta = None if a["score"] is None or b["score"] is None else round(b["score"] - a["score"], 3)
    return {"before": a["score"], "after": b["score"], "delta": delta, "common_measured_features": len(rows)}


def _map_range(before_rows, after_rows, identifiers):
    before_by_id = {row.id: index for index, row in enumerate(before_rows)}
    after_by_id = {row.id: index for index, row in enumerate(after_rows)}
    indexes = [before_by_id[key] for key in identifiers if key in before_by_id]
    if not indexes:
        return [], []
    low, high = min(indexes), max(indexes)
    left = next((after_by_id[row.id] for row in reversed(before_rows[:low]) if row.id in after_by_id), -1)
    right = next((after_by_id[row.id] for row in before_rows[high + 1:] if row.id in after_by_id), len(after_rows))
    if left >= right:
        retained = [row for row in after_rows if row.id in identifiers]
    else:
        retained = after_rows[left + 1:right]
    return before_rows[low:high + 1], retained


def _locally(rows, key, low_high):
    if not rows:
        return None, None
    if key == "sentence_max":
        value = max((len(body_chars(sentence[2])) for row in rows for sentence in sentences(plain(row.text))), default=0)
    elif key == "equal_opening":
        first = [body_chars(row.text)[:5] for row in rows]
        value = sum(a == b and len(a) >= 5 for a, b in zip(first, first[1:]))
        return value, value
    else:
        measured = measure(rows, include_channels=False, include_ngrams=False)
        value = measured.features.get(key)
    if value is None or not low_high:
        return value, None
    return value, max(0, low_high[0] - value, value - low_high[1])


def _task_shifts(before, after, tasks):
    result = []
    for task in tasks:
        obj(task, "修改任务")
        paragraph = next((row for row in before.paragraphs if row.id == task.get("paragraph_id")), None)
        if not paragraph or paragraph.digest != task.get("original_text_hash"):
            raise InputError(f"任务锚点已变化：{task.get('task_id')}")
        guard = obj(task.get("target_feature", {}), "target_feature")
        key = guard.get("feature_id")
        span = obj(task.get("evidence_scope", {}), "evidence_scope")
        a, b = _map_range(before.paragraphs, after.paragraphs, span.get("paragraph_ids", [paragraph.id]))
        x, da = _locally(a, key, guard.get("interval")) if key else (None, None)
        y, db = _locally(b, key, guard.get("interval")) if key else (None, None)
        result.append({
            "task_id": task["task_id"], "paragraph_id": paragraph.id,
            "original_text_hash": paragraph.digest, "feature_id": key,
            "before": x, "after": y, "interval": guard.get("interval"),
            "distance_before": da, "distance_after": db,
            "improved": da is not None and db is not None and da - db > 0.0001,
            "anchor_changed": paragraph.id not in {row.id for row in b if row.digest == paragraph.digest},
        })
    return result


def _editor(review, before, after, protections):
    if not review:
        return {"status": "requires_editor", "quality": None, "facts": {}, "originality": None,
                "semantic_improvement": False, "notes": ""}
    if review.get("before_version") != before.version or review.get("after_version") != after.version:
        raise InputError("编辑意见与修改前后文件的版本不一致")
    verdicts = ("pass", "fail", "needs_review")
    for field in ("quality", "originality"):
        if review.get(field) not in verdicts:
            raise InputError(f"编辑意见的 {field} 应为 pass、fail 或 needs_review")
    facts = obj(review.get("facts", {}), "facts")
    if any(value not in verdicts for value in facts.values()):
        raise InputError("情节事实审核应为 pass、fail 或 needs_review")
    values = [review["quality"], review["originality"],
              *(facts.get(fact["id"], "needs_review") for fact in protections["plot_facts"])]
    status = "fail" if "fail" in values else "pass" if all(value == "pass" for value in values) else "requires_editor"
    if type(review.get("semantic_improvement", False)) is not bool:
        raise InputError("semantic_improvement 应为布尔值")
    return {"status": status, "quality": review["quality"], "originality": review["originality"], "facts": facts,
            "semantic_improvement": review.get("semantic_improvement", False),
            "notes": text(review.get("notes"), "编辑意见 notes")}


def validate(before, after, profile, task_report=None, selected=(), protected=None, review=None):
    if not after.paragraphs:
        raise InputError("修订稿没有正文")
    tasks = array(task_report.get("tasks", []), "tasks") if task_report else []
    if task_report and (task_report.get("document_version") != before.version or task_report.get("profile_id") != profile["profile_id"]):
        raise InputError("修改任务与原稿版本或档案不一致")
    if selected:
        tasks = [task for task in tasks if task.get("task_id") in selected]
        if set(selected) != {task["task_id"] for task in tasks}:
            raise InputError("选中的任务 ID 不在报告里")
    checks = preservation(protected if protected is not None else task_report.get("protected") if task_report else None)
    shifts = _task_shifts(before, after, tasks)
    prior = quantitative(measure(before.paragraphs), profile)
    current = quantitative(measure(after.paragraphs), profile)
    common = _shared_shift(prior, current, profile["confidence"]["provisional"])
    missing = [phrase for phrase in checks["must_include"] if phrase not in after.text]
    before_copy = scan_overlap(before, profile["content_sketches"])
    after_copy = scan_overlap(after, profile["content_sketches"])
    old_chars = body_chars("".join(plain(row.text) for row in before.paragraphs)).lower()
    intro = []
    for occurrence in after_copy["evidence"]:
        span = after.text[slice(*occurrence["character_range"])]
        if occurrence["normalized_length"] >= COPY_WIDTH and body_chars(span).lower() not in old_chars:
            intro.append(occurrence)
    editor = _editor(review, before, after, checks)
    reasons = []
    material_regression = common["delta"] is not None and common["delta"] < -3
    objective_better = (any(row["improved"] and row["anchor_changed"] for row in shifts)
                        if tasks else common["delta"] is not None and common["delta"] >= 0.25)
    if before.version == after.version:
        reasons.append("正文版本相同")
    if missing:
        reasons.append("缺少要求精确保留的文字")
    if any(row["normalized_length"] >= 28 for row in intro):
        reasons.append("出现新增的长段字面相同片段")
    if editor["status"] == "fail":
        reasons.append("编辑审核发现质量、原创性或情节事实问题")
    if material_regression and not editor["semantic_improvement"]:
        reasons.append("共同统计项的文风匹配出现明显回退")
    if reasons:
        decision = "reject"
    elif editor["status"] != "pass":
        decision = "needs_editor"
        reasons.append("补充对应版本的编辑意见并核对情节事实")
    elif objective_better or editor["semantic_improvement"]:
        decision = "accept"
        reasons.append("定点指标改善或编辑确认语义改善，且通过保留信息和质量检查")
    else:
        decision = "reject"
        reasons.append("本次未达到定点改善或编辑认可的语义改善")
    return {
        "kind": "revision_validation", "algorithm_version": ALGORITHM_VERSION,
        "profile_id": profile["profile_id"], "before_version": before.version, "after_version": after.version,
        "decision": decision, "reasons": reasons, "changes": {"same_text": before.version == after.version},
        "language": {"before": prior["index"], "after": current["index"], "common_metrics": common,
                     "selected_tasks": shifts},
        "preservation": {"required": checks, "missing_exact_phrases": missing, "editor_facts": editor["facts"]},
        "originality": {"before": before_copy, "after": after_copy, "new_evidence": intro},
        "editor": editor,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tasks", type=Path)
    parser.add_argument("--task-id", action="append", default=[])
    parser.add_argument("--preserve", type=Path)
    parser.add_argument("--editor-review", type=Path)
    parser.add_argument("--diff", type=Path)
    parser.add_argument("--require-accept", action="store_true")
    args = parser.parse_args()
    inputs = [args.before, args.after, args.profile, args.tasks, args.preserve, args.editor_review]
    distinct_output(args.output, *inputs, args.diff)
    if args.diff:
        distinct_output(args.diff, *inputs)
    tasks = object_json(args.tasks) if args.tasks else None
    layout = obj(tasks.get("layout", {}), "layout") if tasks else {}
    previous = array(layout.get("paragraphs", []), "layout.paragraphs")
    for row in previous:
        obj(row, "layout.paragraphs 条目")
        pid = text(row.get("paragraph_id"), "paragraph_id")
        digest = text(row.get("original_text_hash"), "original_text_hash")
        if not PARAGRAPH_PATTERN.fullmatch(pid) or not HASH_PATTERN.fullmatch(digest):
            raise InputError("任务报告中的段落定位无效")
    next_id = 1 + max((int(row["paragraph_id"][1:]) for row in previous), default=0)
    before = parse(read_source(args.before), previous, next_id)
    after = parse(read_source(args.after), before.layout()["paragraphs"], before.next_id)
    result = validate(before, after, load_profile(args.profile), tasks, args.task_id,
                      object_json(args.preserve) if args.preserve else None,
                      object_json(args.editor_review) if args.editor_review else None)
    if args.diff:
        diff = unified_diff(before.text.splitlines(), after.text.splitlines(), args.before.name, args.after.name, lineterm="")
        write_text(args.diff, "\n".join(diff) + "\n")
    write_json(args.output, result)
    return int(args.require_accept and result["decision"] != "accept")


if __name__ == "__main__":
    raise SystemExit(command(main))

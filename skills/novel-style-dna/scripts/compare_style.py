#!/usr/bin/env python3
"""Compare prose to a profile, multiple texts to each other, or portable profiles."""

import argparse
from itertools import combinations
from pathlib import Path

from common import ALGORITHM_VERSION, InputError, command, distinct_output, document_paths, object_json, write_json
from document import SUFFIXES, parse, read_source
from extract_style import fingerprint
from metrics import FEATURES
from overlap import topic_comparison
from profile_model import array, build, load_profile, obj, text
from scoring import index, manuscript_report


def annotation(payload, candidate, target):
    for row in array(payload.get("annotations", []), "annotations"):
        obj(row, "annotation")
        if row.get("candidate") == candidate and row.get("target") == target:
            for field in ("narrative_style", "content_notes"):
                text(row.get(field), field)
            if not array(row.get("evidence"), "evidence"):
                raise InputError("叙事比较需要可回看的证据")
            return {"status": "editor_assessment", **row}
    return None


def profile_pair(left, right, narrative):
    features = {}
    a = left["feature_distributions"]["numeric"]
    b = right["feature_distributions"]["numeric"]
    for key, feature in FEATURES.items():
        if key not in a or key not in b or not a[key]["score_eligible"] or not b[key]["score_eligible"]:
            continue
        lo, hi = a[key], b[key]
        gap = max(0, lo["low"] - hi["high"], hi["low"] - lo["high"])
        features[key] = {
            "label": feature.name, "left_median": lo["median"], "right_median": hi["median"],
            "left_interval": [lo["low"], lo["high"]], "right_interval": [hi["low"], hi["high"]],
            "group": feature.group, "deviation": round(gap / max(lo["scale"], hi["scale"]), 6),
            "weight": (left["feature_weights"].get(key, 0) + right["feature_weights"].get(key, 0)) / 2,
            "reliability": min(lo["reliability"], hi["reliability"]), "status": "measured",
        }
    comparisons = []
    for a_id, left_sketch in left["content_sketches"].items():
        for b_id, right_sketch in right["content_sketches"].items():
            a_keys, b_keys = set(left_sketch["copy_keys"]), set(right_sketch["copy_keys"])
            comparisons.append({
                "left_source": a_id, "right_source": b_id,
                "content_similarity": topic_comparison(left_sketch, right_sketch),
                "shared_literal_fingerprints": len(a_keys & b_keys) if left_sketch["copy_width"] == right_sketch["copy_width"] else None,
            })
    chars = min(left["confidence"]["source_characters"], right["confidence"]["source_characters"])
    return {
        "left_profile": left["profile_id"], "right_profile": right["profile_id"],
        "language": {"method": "numeric_interval_gap", "index": index(features.values(), chars,
                     left["confidence"]["provisional"] or right["confidence"]["provisional"]), "numeric": features},
        "narrative": narrative or {"status": "requires_editor", "left_rules": left["writing_rules"],
                                   "right_rules": right["writing_rules"]},
        "source_pair_evidence": comparisons,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--input", nargs="+", help="小说文件或目录")
    sources.add_argument("--profiles", nargs="+", help="至少两个已建档的 JSON 文件")
    parser.add_argument("--profile", type=Path, help="指定目标档案")
    parser.add_argument("--narrative-analysis", type=Path, help="Work 的叙事结构和情节比较观察")
    parser.add_argument("--ignore-term", action="append", default=[], help="无目标档案时，内容三元组共同排除的词")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    notes = object_json(args.narrative_analysis) if args.narrative_analysis else {}
    if args.profiles:
        if args.profile or args.ignore_term or len(set(map(Path, args.profiles))) < 2:
            raise InputError("--profiles 需要至少两份独立档案")
        paths = [Path(path) for path in args.profiles]
        distinct_output(args.output, *paths, args.narrative_analysis)
        profiles = [load_profile(path) for path in paths]
        write_json(args.output, {"kind": "profile_comparison", "algorithm_version": ALGORITHM_VERSION,
                                 "pairs": [profile_pair(a, b, annotation(notes, a["profile_id"], b["profile_id"]))
                                           for a, b in combinations(profiles, 2)]})
        return
    paths = document_paths(args.input, SUFFIXES)
    distinct_output(args.output, *paths, args.profile, args.narrative_analysis)
    if args.profile and args.ignore_term:
        raise InputError("有目标档案时沿用建档时的内容过滤词。如需调整请重建档案。")
    docs = [(path, parse(read_source(path))) for path in paths]
    if any(not doc.paragraphs for _, doc in docs):
        raise InputError("存在没有正文的输入")
    if args.profile:
        target = load_profile(args.profile)
        reports = []
        for path, doc in docs:
            report = manuscript_report(doc, target, annotation(notes, path.name, target["profile_id"]))
            reports.append({"candidate_name": path.name, **report})
        output = reports[0] if len(reports) == 1 else {"kind": "batch_comparison", "reports": reports}
    else:
        if len(docs) < 2:
            raise InputError("请提供目标 --profile 或两篇以上文本")
        pairs = []
        profiles = [build([fingerprint(doc, path.name, args.ignore_term)], name=path.name) for path, doc in docs]
        for i, j in combinations(range(len(docs)), 2):
            a_path, a = docs[i]
            b_path, b = docs[j]
            forward = manuscript_report(a, profiles[j], annotation(notes, a_path.name, b_path.name))
            reverse = manuscript_report(b, profiles[i], annotation(notes, b_path.name, a_path.name))
            scores = [row["language"]["index"]["score"] for row in (forward, reverse)]
            pairs.append({"left": a_path.name, "right": b_path.name,
                          "symmetric_language_index": round(sum(scores) / 2, 3) if None not in scores else None,
                          "left_to_right": forward, "right_to_left": reverse})
        output = {"kind": "manuscript_comparison", "algorithm_version": ALGORITHM_VERSION, "pairs": pairs}
    write_json(args.output, output)


if __name__ == "__main__":
    raise SystemExit(command(main))

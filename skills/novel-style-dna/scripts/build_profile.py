#!/usr/bin/env python3
"""Build a reusable profile and four Markdown guides from extracted fingerprints."""

import argparse
from pathlib import Path

from common import InputError, command, distinct_output, document_paths, object_json, write_json, write_text
from metrics import FEATURES
from profile_model import build


def _bullets(items, empty):
    return "\n".join(f"- {item}" for item in items) if items else empty


def render_for(profile):
    stamp = f"档案 {profile['profile_id']} · 算法 {profile['algorithm_version']}"
    confidence = profile["confidence"]
    top = profile["feature_distributions"]["numeric"]
    rows = ["| 指标 | 中位数 | 合理区间 | 来源样本 |", "| --- | ---: | ---: | ---: |"]
    for key in ("sentence_mean", "sentence_short", "sentence_very_long", "paragraph_mean", "dialogue_share",
                "lex_colloquial", "punct_comma", "time_density", "numeric_density"):
        if key in top:
            row = top[key]
            rows.append(f"| {FEATURES[key].name} | {row['median']:.3g} | {row['low']:.3g}–{row['high']:.3g} | {row['eligible_sources']} |")
    summary = [f"# {profile['profile_name']}", stamp,
               f"语料 {profile['source_count']} 篇，{confidence['source_characters']} 字。"
               f"题材 {profile['genre']} · 视角 {profile['narrative_perspective']}。",
               f"档案可信度 {confidence['score']:.3f}，{'暂定档案' if confidence['provisional'] else '多样本档案'}。",
               "## 部分数值区间", "\n".join(rows), "## 场景例外",
               _bullets(profile["contextual_exceptions"], "根据场景目的做逐段判断。")]
    learning = ["# 学习报告", stamp, "## 来源",
                _bullets([f"{row['name']} · {row['chars']} 字 · {row['source_id']}"
                          + (f" · {row['provenance']}" if "provenance" in row else "")
                          for row in profile["source_manifest"]], "无来源。"), "## 语义证据"]
    if profile["semantic_features"]:
        lines = []
        for row in profile["semantic_features"]:
            locations = "、".join(f"{ev['source_id']} 第 {ev['line_start']}–{ev['line_end']} 行" for ev in row["evidence"])
            lines.append(f"- **{row['name']}**。{row['observation']} 证据在 {locations}，"
                         f"覆盖 {row['coverage']['observed_sources']}/{row['coverage']['total_sources']} 篇，"
                         f"编辑判断置信度 {row['confidence']:.2f}。")
        learning.append("\n".join(lines))
    else:
        learning.append("这次运行构建了客观档案。可添加带行号的语义证据后重新生成合并档案。")
    return {
        "style_summary.md": "\n\n".join(summary) + "\n",
        "writing_rules.md": "\n\n".join(["# 写作规则", stamp,
                                        _bullets(profile["writing_rules"], "请结合用户大纲和场景目的制定写作规则。")]) + "\n",
        "revision_rules.md": "\n\n".join(["# 修订规则", stamp,
                                         _bullets(profile["revision_rules"], "按偏差报告和上下文判断局部修改。")]) + "\n",
        "learning_report.md": "\n\n".join(learning) + "\n",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs="+", required=True, help="指纹 JSON 文件或目录")
    parser.add_argument("--semantic-analysis", type=Path, help="Work 提交的深层编辑观察 JSON")
    parser.add_argument("--preferences", type=Path, help="创作偏好 JSON")
    parser.add_argument("--name")
    parser.add_argument("--output", required=True, type=Path, help="档案 JSON 路径")
    args = parser.parse_args()
    sources = document_paths(args.input, {".json"})
    items = []
    explicit = {Path(value).resolve() for value in args.input if Path(value).is_file()}
    for filename in sources:
        item = object_json(filename)
        if item.get("kind") == "style_fingerprint":
            items.append(item)
        elif filename.resolve() in explicit:
            raise InputError(f"此文件需要是文风指纹：{filename}")
    analysis = object_json(args.semantic_analysis) if args.semantic_analysis else None
    preferences = object_json(args.preferences) if args.preferences else None
    result = build(items, analysis, preferences, args.name)
    guides = render_for(result)
    all_inputs = [*sources, args.semantic_analysis, args.preferences]
    distinct_output(args.output, *all_inputs, *(args.output.parent / name for name in guides))
    for name in guides:
        distinct_output(args.output.parent / name, *all_inputs)
    write_json(args.output, result)
    for name, content in guides.items():
        write_text(args.output.parent / name, content)


if __name__ == "__main__":
    raise SystemExit(command(main))

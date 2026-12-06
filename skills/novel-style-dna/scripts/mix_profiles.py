#!/usr/bin/env python3
"""Mix quantitative ranges and choose semantic rules with explicit priorities."""

import argparse
import math
from collections import Counter
from pathlib import Path

from build_profile import render_for
from common import InputError, command, distinct_output, object_json, write_json, write_text
from metrics import DISTRIBUTION_GROUP, FEATURES
from profile_model import CHANNELS, SEMANTIC_DIMENSIONS, finish_profile, load_profile, number, obj, string_list, text

GROUPS = {"lexicon", "syntax", "punctuation", "paragraph", "dialogue"}


def _choose(value, profiles):
    value = str(value)
    matches = [index for index, p in enumerate(profiles)
               if value in (str(index + 1), p["profile_id"], p["profile_name"])]
    if len(matches) != 1:
        raise InputError(f"融合选项需要指向唯一档案：{value}")
    return matches[0]


def _weighted(entries, getter):
    return sum(weight * getter(row) for row, weight, _ in entries) / sum(weight for _, weight, _ in entries)


def _dominant(entries):
    return max(entries, key=lambda item: (item[1], item[0].get("reliability", 0), -item[2]))


def _numeric(entries, source_count, divergent):
    primary, _, _ = _dominant(entries)
    if len(entries) == 1 or divergent:
        return dict(primary)
    result = {key: round(_weighted(entries, lambda row: row[key]), 6)
              for key in ("mean", "median", "p10", "p25", "p75", "p90", "low", "high", "reliability")}
    variance = _weighted(entries, lambda row: row["std"] ** 2 + (row["mean"] - result["mean"]) ** 2)
    result.update(std=round(math.sqrt(variance), 6), scale=max(primary["scale"], round(math.sqrt(variance), 6)),
                  eligible_sources=min(source_count, sum(row["eligible_sources"] for row, _, _ in entries)),
                  observed_sources=min(source_count, sum(row["observed_sources"] for row, _, _ in entries)),
                  score_eligible=any(row["score_eligible"] for row, _, _ in entries))
    return result


def mix(profiles, weights=None, config=None, name=None):
    config = {} if config is None else obj(config, "融合配置")
    weights = list(weights or [1] * len(profiles))
    if len(profiles) < 2 or len(profiles) != len(weights) or len({p["profile_id"] for p in profiles}) != len(profiles):
        raise InputError("融合需要至少两份不同档案，以及对应数量的权重")
    if any(not number(weight) or weight < 0 or weight > 1000000 for weight in weights) or not sum(weights):
        raise InputError("融合权重需在 0–1000000 内且总和大于 0")
    total = sum(weights)
    weights = [value / total for value in weights]
    order = sorted(range(len(profiles)), key=lambda index: (-weights[index], index))
    manifest, sketches = {}, {}
    for index in order:
        for entry in profiles[index]["source_manifest"]:
            manifest.setdefault(entry["source_id"], entry)
        for key, value in profiles[index]["content_sketches"].items():
            sketches.setdefault(key, value)
    numeric_picks = {key: _choose(value, profiles) for key, value in
                     obj(config.get("objective_dimensions", {}), "objective_dimensions").items()}
    if any(key not in FEATURES and key not in GROUPS for key in numeric_picks):
        raise InputError("客观分维度选择需要已知特征 ID 或指标组名")
    semantic_picks = {key: _choose(value, profiles) for key, value in
                      obj(config.get("semantic_dimensions", {}), "semantic_dimensions").items()}
    if set(semantic_picks) - set(SEMANTIC_DIMENSIONS):
        raise InputError("语义分维度选择包含未知维度")
    conflicts, decisions = [], []
    count = len(manifest)

    def fit_numerics(collections, label):
        result = {}
        for key in FEATURES:
            feature = FEATURES[key]
            choice = numeric_picks.get(key, numeric_picks.get(feature.group))
            entries = [(fits[key], weights[index], index) for index, fits in enumerate(collections)
                       if key in fits and weights[index] and (choice is None or index == choice)]
            if choice is not None and key in collections[choice]:
                entries = [(collections[choice][key], 1, choice)]
            if not entries:
                continue
            covered = [item for item in entries if item[0]["score_eligible"]]
            entries = covered or entries
            divergent = (len(covered) > 1 and
                         max(row["low"] for row, _, _ in covered) > min(row["high"] for row, _, _ in covered))
            if divergent:
                conflicts.append({"kind": "nonoverlapping_intervals", "dimension": label, "feature_id": key,
                                  "selected": profiles[_dominant(covered)[2]]["profile_id"]})
            result[key] = _numeric(entries, count, divergent)
        return result

    catalog = [profile["feature_distributions"] for profile in profiles]
    numeric = fit_numerics([item["numeric"] for item in catalog], "document")
    channels = {label: fit_numerics([item["channels"].get(label, {}) for item in catalog], label) for label in CHANNELS}
    categorical = {}
    for key in sorted(set().union(*(item["categorical"] for item in catalog))):
        choice = numeric_picks.get(DISTRIBUTION_GROUP.get(key))
        entries = [(dists["categorical"][key], weights[i], i) for i, dists in enumerate(catalog)
                   if key in dists["categorical"] and weights[i] and (choice is None or choice == i)]
        if choice is not None and key in catalog[choice]["categorical"]:
            entries = [(catalog[choice]["categorical"][key], 1, choice)]
        if not entries:
            continue
        center = Counter()
        divisor = sum(weight for _, weight, _ in entries)
        for row, weight, _ in entries:
            center.update({key: value * weight / divisor for key, value in row["probabilities"].items()})
        categorical[key] = {"probabilities": dict(center),
                            "eligible_sources": min(count, sum(row["eligible_sources"] for row, _, _ in entries)),
                            "allowance": max(row["allowance"] for row, _, _ in entries),
                            "reliability": round(_weighted(entries, lambda row: row["reliability"]), 6)}
    adjusts = {}
    for key, value in obj(config.get("creative_ranges", {}), "creative_ranges").items():
        obj(value, key)
        low, high = value.get("low"), value.get("high")
        if key not in numeric or not numeric[key]["score_eligible"] or not number(low) or not number(high) or not 0 <= low <= high:
            raise InputError(f"文风偏好范围无效：{key}")
        if FEATURES[key].unit == "比例" and high > 1:
            raise InputError(f"比例型目标范围须在 0–1：{key}")
        fit = numeric[key]
        adjusts[key] = {"measured_interval": [fit["low"], fit["high"]], "chosen_interval": [low, high],
                        "reason": text(value.get("reason"), "人工调整理由")}
        fit["low"], fit["high"] = low, high

    semantic = []
    for dim in SEMANTIC_DIMENSIONS:
        choices = {i: [row for row in profiles[i]["semantic_features"] if row["dimension"] == dim] for i in order}
        available = [i for i in order if choices[i] and weights[i]]
        choice = semantic_picks.get(dim, available[0] if available else None)
        if choice is None:
            continue
        if not choices[choice]:
            raise InputError(f"已选档案缺少 {dim} 语义证据")
        chosen = profiles[choice]["profile_id"]
        decisions.append({"dimension": dim, "selected": chosen,
                          "alternatives": [profiles[i]["profile_id"] for i in available if i != choice],
                          "reason": "用户指定" if dim in semantic_picks else "在有证据的档案中按权重排序"})
        for row in choices[choice]:
            coverage = {**row["coverage"], "total_sources": count}
            semantic.append({**row, "feature_id": f"{chosen}.{row['feature_id']}",
                             "coverage": coverage, "source_profile": chosen})
    primary = profiles[order[0]]
    explicit = string_list(config.get("rule_decisions", []), "rule_decisions")
    total_chars = sum(row["chars"] for row in manifest.values())
    mixed = {
        **primary, "profile_name": text(name or "融合文风", "profile_name"), "profile_origin": "mixed",
        "genre": text(config.get("genre", primary["genre"]), "genre"),
        "narrative_perspective": text(config.get("narrative_perspective", primary["narrative_perspective"]), "narrative_perspective"),
        "source_count": count, "source_manifest": list(manifest.values()), "content_sketches": sketches,
        "objective_features": {key: fit["median"] for key, fit in numeric.items()},
        "feature_distributions": {"numeric": numeric, "categorical": categorical, "channels": channels},
        "feature_weights": {key: (profiles[numeric_picks.get(key, numeric_picks.get(feature.group))]["feature_weights"].get(key, feature.weight)
                                  if key in numeric_picks or feature.group in numeric_picks else round(sum(
                                      weight * profile["feature_weights"].get(key, feature.weight)
                                      for weight, profile in zip(weights, profiles)), 6))
                            for key, feature in FEATURES.items() if feature.weight},
        "semantic_features": semantic,
        "writing_rules": list(dict.fromkeys(explicit + [row["writing_rule"] for row in semantic])),
        "revision_rules": list(dict.fromkeys(explicit + [row["revision_rule"] for row in semantic])),
        "contextual_exceptions": list(dict.fromkeys(primary["contextual_exceptions"] +
                                                    string_list(config.get("contextual_exceptions", []), "contextual_exceptions"))),
        "confidence": {"score": round(sum(weight * profile["confidence"]["score"] for weight, profile in zip(weights, profiles)), 4),
                       "provisional": any(weights[i] and p["confidence"]["provisional"] for i, p in enumerate(profiles)),
                       "source_characters": total_chars, "semantic_dimensions": sorted({row["dimension"] for row in semantic})},
        "user_preferences": config,
        "mix": {"components": [{"profile_id": profile["profile_id"], "weight": weights[index]} for index, profile in enumerate(profiles)],
                "objective_picks": {key: profiles[i]["profile_id"] for key, i in numeric_picks.items()},
                "semantic_picks": decisions, "conflicts": conflicts,
                "creative_adjustments": adjusts, "rule_decisions": explicit},
    }
    return finish_profile(mixed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles", nargs="+", type=Path, required=True)
    parser.add_argument("--weights", nargs="+", type=float)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--name")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    sources = [*args.profiles, args.config]
    result = mix([load_profile(path) for path in args.profiles], args.weights,
                 object_json(args.config) if args.config else None, args.name)
    guides = render_for(result)
    distinct_output(args.output, *sources, *(args.output.parent / name for name in guides))
    for name in guides:
        distinct_output(args.output.parent / name, *sources)
    write_json(args.output, result)
    for name, content in guides.items():
        write_text(args.output.parent / name, content)


if __name__ == "__main__":
    raise SystemExit(command(main))

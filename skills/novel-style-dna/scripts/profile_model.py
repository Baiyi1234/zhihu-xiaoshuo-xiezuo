"""Build and validate portable profiles from objective measurements and editorial observations."""

import math
import re
import statistics
from collections import Counter

from common import ALGORITHM_VERSION, InputError, canonical_sha, object_json
from metrics import DISTRIBUTIONS, FEATURES, quantile

SEMANTIC_DIMENSIONS = ("narrator", "characters", "narrative", "life_details", "language")
CHANNELS = ("dialogue", "narration")
PRIOR = {
    "priority": ["用户指定必须保留的信息", "人物、因果与时间线", "阅读质量", "文风区间"],
    "literal_match_min_chars": 20, "collect_reference_text": False,
    "editor_required": ["专名与关系", "独特场景及物件组合", "核心情节与反转", "显著重复句"],
}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def obj(value, label):
    if not isinstance(value, dict):
        raise InputError(f"{label} 应为 JSON 对象")
    return value


def array(value, label):
    if not isinstance(value, list):
        raise InputError(f"{label} 应为 JSON 数组")
    return value


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{label} 应为非空字符串")
    return value.strip()


def string_list(value, label):
    return list(dict.fromkeys(text(entry, label) for entry in array(value, label)))


def valid_source(entry):
    obj(entry, "source_manifest 条目")
    for key in ("source_id", "name", "sha256"):
        text(entry.get(key), f"source.{key}")
    if not re.fullmatch("[a-f0-9]{64}", entry["sha256"]):
        raise InputError("来源 SHA-256 格式无效")
    if type(entry.get("chars")) is not int or entry["chars"] < 1:
        raise InputError("来源字数必须是正整数")
    return entry


def valid_analysis(analysis, manifest):
    obj(analysis, "semantic_analysis")
    sources = {entry["source_id"] for entry in manifest}
    observations = []
    used = set()
    for row in array(analysis.get("semantic_features", []), "semantic_features"):
        obj(row, "语义特征")
        dimension = row.get("dimension")
        if dimension not in SEMANTIC_DIMENSIONS:
            raise InputError(f"语义维度无效：{dimension}")
        feature_id = text(row.get("feature_id"), "feature_id")
        if feature_id in used:
            raise InputError(f"重复的语义特征 ID：{feature_id}")
        used.add(feature_id)
        for key in ("name", "observation", "writing_rule", "revision_rule"):
            text(row.get(key), key)
        evidence = array(row.get("evidence"), "evidence")
        if not evidence:
            raise InputError(f"{feature_id} 缺少能回看的证据")
        for item in evidence:
            obj(item, "evidence 条目")
            if item.get("source_id") not in sources:
                raise InputError(f"{feature_id} 引用了档案以外的来源：{item.get('source_id')}")
            start, end = item.get("line_start"), item.get("line_end")
            if type(start) is not int or type(end) is not int or not 1 <= start <= end:
                raise InputError(f"{feature_id} 的证据行号无效")
            text(item.get("reason"), "evidence.reason")
        if not number(row.get("confidence")) or not 0 <= row["confidence"] <= 1:
            raise InputError(f"{feature_id} 的编辑置信度必须在 0–1 内")
        string_list(row.get("nontransferable"), "nontransferable")
        observations.append({**row, "coverage": {
            "observed_sources": len({item["source_id"] for item in evidence}), "total_sources": len(sources),
        }})
    return observations


def normalize_counts(values):
    total = sum(values.values())
    return {key: value / total for key, value in values.items() if value and total}


def distribution_distance(left, right):
    """Square-root Jensen–Shannon distance, normalised to the interval [0, 1]."""
    left, right = normalize_counts(left), normalize_counts(right)
    distance = 0
    for key in sorted(left.keys() | right.keys()):
        p, q = left.get(key, 0), right.get(key, 0)
        center = (p + q) / 2
        if p:
            distance += p * math.log2(p / center) / 2
        if q:
            distance += q * math.log2(q / center) / 2
    return math.sqrt(max(0, distance))


def _numeric_fit(values, all_values, feature, source_count):
    if not all_values:
        return None
    data = values or all_values
    mean = statistics.mean(data)
    median = statistics.median(data)
    std = statistics.pstdev(data)
    p10, p25, p75, p90 = (quantile(data, x) for x in (0.1, 0.25, 0.75, 0.9))
    padding = (0.8 if len(values) >= 3 else 1.25) * feature.floor
    lower = max(0, p10 - padding)
    upper = p90 + padding
    if feature.unit == "比例":
        upper = min(1, upper)
    reliability = min(1, len(values) / 3) * (0.5 + 0.5 * len(values) / source_count)
    return {
        "mean": round(mean, 6), "median": round(median, 6), "std": round(std, 6),
        "p10": round(p10, 6), "p25": round(p25, 6), "p75": round(p75, 6), "p90": round(p90, 6),
        "low": round(lower, 6), "high": round(upper, 6),
        "scale": round(max(feature.floor, std, (p90 - p10) / 2), 6),
        "eligible_sources": len(values), "observed_sources": len(all_values),
        "reliability": round(reliability, 6), "score_eligible": bool(values and feature.weight),
    }


def _feature_fits(blocks, source_count):
    fits = {}
    for key, feature in FEATURES.items():
        suitable, observed = [], []
        for block in blocks:
            val = block["features"].get(key)
            if number(val):
                observed.append(val)
                if block["support"].get(feature.sample, 0) >= feature.minimum:
                    suitable.append(val)
        result = _numeric_fit(suitable, observed, feature, source_count)
        if result is not None:
            fits[key] = result
    return fits


def _categorical_fit(fingerprints, source_count):
    profiles = {}
    for key, (_, sample, minimum, _, _) in DISTRIBUTIONS.items():
        # Raw lexical fingerprints stay in the extraction result, never in portable profiles.
        if key.startswith("character_"):
            continue
        vectors = []
        for item in fingerprints:
            if item["support"].get(sample, 0) >= minimum:
                vector = normalize_counts(item["distributions"].get(key, {}))
                if vector:
                    vectors.append(vector)
        if not vectors:
            continue
        center = Counter()
        for vector in vectors:
            center.update(vector)
        probabilities = {key: round(value / len(vectors), 8) for key, value in sorted(center.items())}
        distances = [distribution_distance(vector, probabilities) for vector in vectors]
        profiles[key] = {
            "probabilities": probabilities, "eligible_sources": len(vectors),
            "reliability": round(min(1, len(vectors) / 3) * (0.5 + 0.5 * len(vectors) / source_count), 6),
            "allowance": round(max(0.14, quantile(distances, 0.9) + (0.05 if len(vectors) >= 3 else 0.10)), 6),
        }
    return profiles


def validate_sketch(sketch):
    obj(sketch, "content_sketch")
    for field in ("copy_width", "copy_distinct", "topic_distinct"):
        if type(sketch.get(field)) is not int or sketch[field] < 0:
            raise InputError(f"内容指纹无效：{field}")
    if any(not isinstance(key, str) for key in array(sketch.get("copy_keys"), "copy_keys")):
        raise InputError("copy_keys 应为字符串数组")
    if any(type(value) is not int or value < 0 for value in obj(sketch.get("topic_keys"), "topic_keys").values()):
        raise InputError("topic_keys 应为非负整数计数")
    string_list(sketch.get("topic_ignore_terms", []), "topic_ignore_terms")


def _consistent_fingerprint(item):
    obj(item, "指纹")
    if item.get("algorithm_version") != ALGORITHM_VERSION or item.get("kind") != "style_fingerprint":
        raise InputError("指纹版本不兼容，请重新提取")
    valid_source(item.get("source"))
    for key in ("features", "support", "distributions", "channels", "content_sketch"):
        obj(item.get(key), f"fingerprint.{key}")
    for key, sample in item["support"].items():
        if type(sample) is not int or sample < 0:
            raise InputError(f"指纹的样本计数无效：{key}")
    for counts in item["distributions"].values():
        for value in obj(counts, "分布").values():
            if not number(value) or value < 0:
                raise InputError("指纹分布计数无效")
    for value in item["features"].values():
        if value is not None and (not number(value) or value < 0):
            raise InputError("指纹的特征值无效")
    for label, channel in item["channels"].items():
        obj(channel, f"channels.{label}")
        obj(channel.get("support"), f"channels.{label}.support")
        obj(channel.get("features"), f"channels.{label}.features")
    validate_sketch(item["content_sketch"])


def finish_profile(profile):
    profile = {key: value for key, value in profile.items() if key != "profile_id"}
    result = {"profile_id": "style-" + canonical_sha(profile)[:20], **profile}
    validate_profile(result)
    return result


def build(fingerprints, analysis=None, preferences=None, name=None):
    analysis = {} if analysis is None else obj(analysis, "semantic_analysis")
    preferences = {} if preferences is None else obj(preferences, "preferences")
    unique = {}
    for item in fingerprints:
        _consistent_fingerprint(item)
        unique.setdefault(item["source"]["sha256"], item)
    items = list(unique.values())
    if not items:
        raise InputError("风格档案需要至少一个有效指纹")
    notes = obj(preferences.get("source_notes", {}), "source_notes")
    manifest = []
    for item in items:
        entry = dict(item["source"])
        if entry["source_id"] in notes or entry["name"] in notes:
            entry["provenance"] = text(notes.get(entry["source_id"], notes.get(entry["name"])), "来源说明")
        manifest.append(entry)
    count = len(items)
    observations = valid_analysis(analysis, manifest)
    fits = _feature_fits(items, count)
    weights = {key: feature.weight for key, feature in FEATURES.items() if feature.weight}
    for key, weight in obj(preferences.get("feature_weights", {}), "feature_weights").items():
        if key not in weights or not number(weight) or not 0 <= weight <= 5:
            raise InputError(f"权重条目无效（仅可调有评分项的 0–5 权重）：{key}")
        weights[key] = weight
    total_chars = sum(entry["chars"] for entry in manifest)
    confidence = round(min(1, count / 4) * min(1, total_chars / 2400), 4)
    genre = preferences.get("genre", analysis.get("genre", "未设定"))
    perspective = preferences.get("narrative_perspective", analysis.get("narrative_perspective", "未设定"))
    return finish_profile({
        "kind": "style_profile", "profile_name": text(name or preferences.get("profile_name") or "未命名文风", "profile_name"),
        "profile_version": 1, "algorithm_version": ALGORITHM_VERSION, "profile_origin": "measured",
        "source_count": count, "source_manifest": manifest, "genre": text(genre, "genre"),
        "narrative_perspective": text(perspective, "narrative_perspective"),
        "objective_features": {key: val["median"] for key, val in fits.items()},
        "feature_distributions": {
            "numeric": fits, "categorical": _categorical_fit(items, count),
            "channels": {channel: _feature_fits([item["channels"].get(channel, {"features": {}, "support": {}})
                                                for item in items], count) for channel in CHANNELS},
        },
        "feature_weights": weights, "semantic_features": observations,
        "writing_rules": string_list([*(row["writing_rule"] for row in observations),
                                       *array(preferences.get("writing_rules", []), "writing_rules")], "writing_rules"),
        "revision_rules": string_list([*(row["revision_rule"] for row in observations),
                                        *array(preferences.get("revision_rules", []), "revision_rules")], "revision_rules"),
        "contextual_exceptions": string_list(analysis.get("contextual_exceptions", []), "contextual_exceptions"),
        "originality_constraints": PRIOR,
        "confidence": {"score": confidence, "provisional": count < 3 or total_chars < 1200,
                       "source_characters": total_chars, "semantic_dimensions": sorted({row["dimension"] for row in observations})},
        "content_sketches": {item["source"]["source_id"]: item["content_sketch"] for item in items},
        "user_preferences": preferences,
    })


def validate_fit(fits):
    for key, fit in obj(fits, "数值区间").items():
        obj(fit, key)
        for attr in ("mean", "median", "std", "p10", "p25", "p75", "p90", "low", "high", "scale", "reliability"):
            if not number(fit.get(attr)) or fit[attr] < 0:
                raise InputError(f"{key}.{attr} 应为非负数值")
        if fit["scale"] <= 0 or fit["low"] > fit["high"] or fit["reliability"] > 1:
            raise InputError(f"{key} 的范围或可靠性无效")
        if type(fit.get("score_eligible")) is not bool:
            raise InputError(f"{key}.score_eligible 应为布尔值")


def validate_profile(profile):
    obj(profile, "profile")
    if profile.get("algorithm_version") != ALGORITHM_VERSION or profile.get("kind") != "style_profile":
        raise InputError("风格档案的算法版本不兼容，请用对应语料重建")
    if profile.get("profile_version") != 1:
        raise InputError("不支持的档案结构版本")
    for key in ("profile_id", "profile_name", "genre", "narrative_perspective", "profile_origin"):
        text(profile.get(key), key)
    manifest = array(profile.get("source_manifest"), "source_manifest")
    if not manifest or profile.get("source_count") != len(manifest):
        raise InputError("source_count 应等于来源清单长度且至少为 1")
    for entry in manifest:
        valid_source(entry)
    if len({entry["source_id"] for entry in manifest}) != len(manifest):
        raise InputError("source_manifest 含重复的来源 ID")
    for key in ("writing_rules", "revision_rules", "contextual_exceptions"):
        string_list(profile.get(key), key)
    valid_analysis({"semantic_features": profile.get("semantic_features")}, manifest)
    obj(profile.get("originality_constraints"), "originality_constraints")
    confidence = obj(profile.get("confidence"), "confidence")
    if not number(confidence.get("score")) or not 0 <= confidence["score"] <= 1:
        raise InputError("档案置信度应在 0–1 内")
    if type(confidence.get("provisional")) is not bool:
        raise InputError("档案应标记 provisional")
    obj(profile.get("objective_features"), "objective_features")
    dists = obj(profile.get("feature_distributions"), "feature_distributions")
    validate_fit(dists.get("numeric"))
    for values in obj(dists.get("channels"), "channels").values():
        validate_fit(values)
    for key, fit in obj(dists.get("categorical"), "categorical").items():
        obj(fit, key)
        for field in ("allowance", "reliability"):
            if not number(fit.get(field)) or not 0 <= fit[field] <= 1:
                raise InputError(f"分布项 {key}.{field} 无效")
        for value in obj(fit.get("probabilities"), "probabilities").values():
            if not number(value) or value < 0:
                raise InputError(f"分布项 {key} 的概率无效")
    for key, value in obj(profile.get("feature_weights"), "feature_weights").items():
        if not number(value) or not 0 <= value <= 5:
            raise InputError(f"权重项 {key} 无效")
    for key, sketch in obj(profile.get("content_sketches"), "content_sketches").items():
        validate_sketch(sketch)
    return profile


def load_profile(path):
    return validate_profile(object_json(path))

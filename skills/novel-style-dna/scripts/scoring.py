"""Explainable, length-aware distance between a manuscript and a style profile."""

import math
from collections import defaultdict

from metrics import DISTRIBUTION_GROUP, DISTRIBUTIONS, FEATURES, measure
from overlap import scan_overlap, sketches, topic_comparison
from profile_model import distribution_distance, normalize_counts

MIN_SCORE_CHARS = 120


def feature_row(feature, actual, support, target, weight):
    row = {
        "feature_id": feature.id, "name": feature.name, "group": feature.group,
        "actual": actual, "unit": feature.unit, "weight": weight, "sample": support,
        "minimum_sample": feature.minimum, "target_interval": [target["low"], target["high"]],
        "target_median": target["median"], "direction": None, "deviation": None,
        "reliability": 0, "needs_revision": False, "priority": "none",
    }
    if feature.weight == 0 or weight == 0:
        row["status"] = "descriptive"
    elif actual is None or support < feature.minimum:
        row["status"] = "insufficient_candidate"
    elif not target["score_eligible"]:
        row["status"] = "insufficient_reference"
    else:
        low, high = row["target_interval"]
        gap = max(low - actual, actual - high, 0)
        deviation = gap / target["scale"]
        reliability = target["reliability"] * min(1, support / (2 * feature.minimum))
        row.update(status="measured", direction="low" if actual < low else "high" if actual > high else "within",
                   deviation=round(deviation, 5), reliability=round(reliability, 5),
                   needs_revision=deviation >= 0.8 and reliability >= 0.15,
                   priority="high" if deviation >= 1.5 and reliability >= 0.35
                   else "review" if deviation >= 0.8 and reliability >= 0.15 else "none")
    return row


def numeric_rows(data, fits, weights):
    return {key: feature_row(feature, data["features"].get(key), data["support"].get(feature.sample, 0), fits[key],
                             weights.get(key, feature.weight))
            for key, feature in FEATURES.items() if key in fits}


def categorical_rows(data, fits):
    result = {}
    for key, target in fits.items():
        if key not in DISTRIBUTION_GROUP:
            continue
        label, sample, minimum, weight, _ = DISTRIBUTIONS[key]
        support = data["support"].get(sample, 0)
        actual = normalize_counts(data["distributions"].get(key, {}))
        row = {"name": label, "actual": {key: round(value, 6) for key, value in actual.items()},
               "target": target["probabilities"], "allowance": target["allowance"], "sample": support,
               "minimum_sample": minimum, "weight": weight, "group": DISTRIBUTION_GROUP[key], "reliability": 0}
        if actual and support >= minimum:
            distance = distribution_distance(actual, target["probabilities"])
            reliability = target["reliability"] * min(1, support / (2 * minimum))
            row.update(status="measured", distance=round(distance, 6), direction="distribution",
                       deviation=round(max(0, distance - target["allowance"]) / 0.28, 6),
                       reliability=round(reliability, 6))
        else:
            row.update(status="insufficient_candidate", distance=None, deviation=None, direction=None)
        row["needs_revision"] = row["deviation"] is not None and row["deviation"] >= 0.8 and row["reliability"] >= 0.15
        row["priority"] = "review" if row["needs_revision"] else "none"
        result[key] = row
    return result


def index(rows, chars, reference_provisional=False, minimum_groups=3):
    totals = defaultdict(lambda: [0.0, 0.0, 0])
    for row in rows:
        if row["status"] == "measured" and row["reliability"] > 0 and row["weight"] > 0:
            weight = row["weight"] * row["reliability"]
            detail = totals[row["group"]]
            detail[0] += weight * min(5, row["deviation"]) ** 2
            detail[1] += weight
            detail[2] += 1
    groups = {key: {"mean_squared_distance": round(sq / weight, 6), "features": count}
              for key, (sq, weight, count) in totals.items()}
    eligible = sum(row["features"] for row in groups.values())
    if chars < MIN_SCORE_CHARS or len(groups) < minimum_groups or eligible < 10:
        return {"score": None, "distance": None, "status": "insufficient",
                "eligible_features": eligible, "groups": groups, "chars": chars}
    distance = math.sqrt(sum(sq / weight for sq, weight, _ in totals.values()) / len(totals))
    return {"score": round(100 * math.exp(-0.40 * distance), 3), "distance": round(distance, 6),
            "status": "provisional" if reference_provisional or chars < 300 else "measured",
            "eligible_features": eligible, "groups": groups, "chars": chars}


def quantitative(measurement, profile, include_channels=True):
    data = measurement.fingerprint()
    targets = profile["feature_distributions"]
    weights = profile["feature_weights"]
    numeric = numeric_rows(data, targets["numeric"], weights)
    categorical = categorical_rows(data, targets["categorical"])
    result = {
        "index": index([*numeric.values(), *categorical.values()], measurement.support["chars"],
                       profile["confidence"]["provisional"]),
        "numeric": numeric, "categorical": categorical,
        "unavailable_reference_metrics": [key for key, feature in FEATURES.items() if feature.weight and key not in numeric],
    }
    if include_channels:
        result["channels"] = {}
        for name, channel in data["channels"].items():
            rows = numeric_rows(channel, targets["channels"].get(name, {}), weights)
            result["channels"][name] = {
                "numeric": rows, "support": channel["support"],
                "index": index(rows.values(), channel["support"]["chars"], profile["confidence"]["provisional"], 2),
            }
    return result


def manuscript_report(document, profile, narrative=None):
    measurements = measure(document.paragraphs)
    sources = profile["content_sketches"]
    filters = {tuple(source.get("topic_ignore_terms", [])) for source in sources.values()}
    candidate_sketches = {terms: sketches(document, terms) for terms in sorted(filters)}
    content = [{
        "source_id": source_id, **topic_comparison(candidate_sketches[tuple(source.get("topic_ignore_terms", []))], source),
    } for source_id, source in sources.items()]
    return {
        "kind": "comparison_report", "algorithm_version": profile["algorithm_version"],
        "document_version": document.version, "profile_id": profile["profile_id"],
        "profile_name": profile["profile_name"], "profile_confidence": profile["confidence"],
        "support": measurements.support, "language": quantitative(measurements, profile),
        "narrative": narrative or {"status": "requires_editor", "dimensions": ["视角", "人物行动", "节奏", "信息释放"]},
        "content_similarity": {"method": "weighted_jaccard_hashed_character_trigrams", "by_source": content},
        "literal_overlap": scan_overlap(document, sources),
    }

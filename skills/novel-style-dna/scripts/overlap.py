"""Separate content resemblance and literal overlap from the language index."""

import hashlib
from bisect import bisect_right
from collections import Counter

from document import body_chars, plain

COPY_WIDTH = 20
COPY_LIMIT = 50000
TOPIC_LIMIT = 4096


def _hash(text):
    return hashlib.blake2b(text.encode("utf-8"), digest_size=8).hexdigest()


def _copy_keys(document):
    positions = [(paragraph.start + offset, char.lower() if char.isascii() else char, paragraph.id)
                 for paragraph in document.paragraphs
                 for offset, char in enumerate(paragraph.text) if char.isalnum()]
    text = "".join(item[1] for item in positions)
    keys = [_hash(text[index:index + COPY_WIDTH]) for index in range(len(positions) - COPY_WIDTH + 1)]
    return positions, keys


def _topic(document, ignore_terms):
    terms = sorted({body_chars(term.lower()) for term in ignore_terms if body_chars(term)}, key=len, reverse=True)
    counts = Counter()
    for paragraph in document.paragraphs:
        text = body_chars(plain(paragraph.text).lower())
        for term in terms:
            text = text.replace(term, "\x00")
        for part in text.split("\x00"):
            counts.update(_hash(part[i:i + 3]) for i in range(len(part) - 2))
    return counts


def sketches(document, ignore_terms=()):
    _, candidate_keys = _copy_keys(document)
    copy_keys = sorted(set(candidate_keys))
    topic_counts = _topic(document, ignore_terms)
    return {
        "copy_width": COPY_WIDTH,
        "copy_keys": copy_keys[:COPY_LIMIT], "copy_distinct": len(copy_keys),
        "topic_keys": {key: topic_counts[key] for key in sorted(topic_counts)[:TOPIC_LIMIT]},
        "topic_distinct": len(topic_counts),
        "topic_ignore_terms": sorted(set(ignore_terms)),
    }


def topic_comparison(candidate, source):
    if candidate.get("topic_ignore_terms", []) != source.get("topic_ignore_terms", []):
        return {"status": "incompatible_topic_filters", "weighted_jaccard": None, "shared_keys": None}
    current = candidate.get("topic_keys", {})
    target = source.get("topic_keys", {})
    if not current or not target:
        return {"status": "insufficient", "weighted_jaccard": None, "shared_keys": 0}
    limits = [max(values) for sketch, values in ((candidate, current), (source, target))
              if sketch.get("topic_distinct", len(values)) > len(values)]
    keys = current.keys() | target.keys()
    if limits:
        cutoff = min(limits)
        keys = {key for key in keys if key <= cutoff}
    common = sum(min(current.get(key, 0), target.get(key, 0)) for key in keys)
    union = sum(max(current.get(key, 0), target.get(key, 0)) for key in keys)
    return {"status": "sampled" if limits else "measured",
            "weighted_jaccard": round(common / union, 6) if union else None,
            "shared_keys": sum(key in current and key in target for key in keys)}


def scan_overlap(document, sources):
    positions, keys = _copy_keys(document)
    evidence = []
    summary = []
    candidate_starts = set()
    paragraph_starts = [p.start for p in document.paragraphs]
    for source_id, source in sources.items():
        stored = source.get("copy_keys", [])
        if source.get("copy_width") != COPY_WIDTH or not stored:
            continue
        stored_set = set(stored)
        matched = [index for index, key in enumerate(keys) if key in stored_set]
        candidate_starts.update(matched)
        runs = []
        for index in matched:
            if runs and index == runs[-1][1] + 1:
                runs[-1][1] = index
            else:
                runs.append([index, index])
        for start, end in runs:
            first, last = positions[start], positions[end + COPY_WIDTH - 1]
            p_index = bisect_right(paragraph_starts, first[0]) - 1
            evidence.append({
                "source_id": source_id, "paragraph_id": first[2],
                "line": document.paragraphs[p_index].line,
                "character_range": [first[0], last[0] + 1],
                "normalized_length": end - start + COPY_WIDTH,
                "candidate_excerpt": document.text[first[0]:last[0] + 1][:120],
            })
        summary.append({
            "source_id": source_id, "matched_windows": len(matched),
            "candidate_windows": len(keys),
            "source_window_coverage": round(len(stored) / max(1, source.get("copy_distinct", len(stored))), 6),
        })
    evidence.sort(key=lambda row: (-row["normalized_length"], row["character_range"][0], row["source_id"]))
    return {
        "status": "measured" if keys and summary else "insufficient",
        "window_width": COPY_WIDTH, "matched_candidate_windows": len(candidate_starts),
        "matched_window_share": round(len(candidate_starts) / len(keys), 6) if keys and summary else None,
        "longest_run": evidence[0]["normalized_length"] if evidence else 0,
        "matched_spans": len(evidence), "evidence": evidence[:20], "sources": summary,
    }

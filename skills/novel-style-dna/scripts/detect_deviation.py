#!/usr/bin/env python3
"""Locate sentence, paragraph, scene and sliding-window deviations."""

import argparse
from pathlib import Path

from common import InputError, command, distinct_output, object_json, write_json
from deviations import locate
from document import parse, read_source
from profile_model import array, load_profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--state", type=Path, help="复用已有写作状态中的段落锚点，只读")
    parser.add_argument("--preserve", type=Path, help="受保护的精确用词和情节事实")
    parser.add_argument("--editor-tasks", type=Path, help="带版本和哈希的语义任务 JSON")
    parser.add_argument("--window-size", type=int, default=5)
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()
    distinct_output(args.output, args.input, args.profile, args.state, args.preserve, args.editor_tasks)
    if args.state:
        from session import load_state

        state = load_state(args.state)
    else:
        state = {}
    document = parse(read_source(args.input), state.get("paragraphs", []), state.get("next_paragraph_id", 1))
    if not document.paragraphs:
        raise InputError("没有可检测的正文段落")
    profile = load_profile(args.profile)
    review = object_json(args.editor_tasks) if args.editor_tasks else {}
    tasks = array(review.get("tasks", []), "tasks")
    write_json(args.output, locate(document, profile, window_size=args.window_size, limit=args.limit,
                                   protected=object_json(args.preserve) if args.preserve else None,
                                   editor_tasks=tasks, full=True))


if __name__ == "__main__":
    raise SystemExit(command(main))

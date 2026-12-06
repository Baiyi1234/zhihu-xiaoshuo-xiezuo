#!/usr/bin/env python3
"""Extract a deterministic style fingerprint from one text or a directory."""

import argparse
from pathlib import Path

from common import ALGORITHM_VERSION, InputError, command, distinct_output, document_paths, write_json
from document import SUFFIXES, parse, read_source
from metrics import measure
from overlap import sketches


def fingerprint(document, source_name, ignore_terms=(), with_layout=False):
    if not document.paragraphs:
        raise InputError(f"未找到正文段落：{source_name}")
    result = measure(document.paragraphs).fingerprint()
    result.update(
        algorithm_version=ALGORITHM_VERSION, kind="style_fingerprint",
        source={"source_id": f"src-{document.version[:16]}", "name": source_name,
                "sha256": document.version, "chars": result["support"]["chars"]},
        content_sketch=sketches(document, ignore_terms),
    )
    if with_layout:
        result["layout"] = document.layout()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs="+", required=True, help="UTF-8 TXT、Markdown、DOCX 文件或目录")
    parser.add_argument("--output", required=True, type=Path, help="单篇可用 JSON 文件，多篇使用目录")
    parser.add_argument("--ignore-term", action="append", default=[], help="内容相似度中排除的专名，可重复")
    parser.add_argument("--layout", action="store_true", help="同时输出各章节、场景和段落位置")
    args = parser.parse_args()
    sources = document_paths(args.input, SUFFIXES)
    single_output = args.output.suffix.lower() == ".json" and not args.output.is_dir()
    if len(sources) != 1 and single_output:
        raise InputError("多篇参考的输出应为目录")
    for source in sources:
        doc = parse(read_source(source))
        output = args.output if single_output else args.output / f"{source.stem}-{doc.version[:10]}.json"
        distinct_output(output, *sources)
        write_json(output, fingerprint(doc, source.name, args.ignore_term, args.layout))


if __name__ == "__main__":
    raise SystemExit(command(main))

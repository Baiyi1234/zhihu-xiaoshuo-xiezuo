"""Shared file and command-line utilities for the offline workflow."""

import hashlib
import json
import os
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ALGORITHM_VERSION = "1.0.0"
MODES = ("LEARN", "WRITE", "REWRITE", "CHECK", "MIX", "COMPARE", "AUTO")


class InputError(ValueError):
    """Invalid input that the caller can correct."""


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_sha(value):
    return sha(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False))


def read_json(path):
    def invalid_number(value):
        raise InputError(f"{path} 含有非法 JSON 数值 {value}")

    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"),
                          parse_constant=invalid_number)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise InputError(f"无法读取 UTF-8 JSON {path}：{error}") from error


def object_json(path):
    value = read_json(path)
    if not isinstance(value, dict):
        raise InputError(f"{path} 的 JSON 根节点应为对象")
    return value


def write_text(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def write_json(path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def distinct_output(output, *inputs):
    target = Path(output).resolve()
    for item in inputs:
        if item is not None and target == Path(item).resolve():
            raise InputError(f"输出路径与输入文件冲突：{output}")


def document_paths(paths, suffixes):
    found = {}
    for name in paths:
        path = Path(name)
        if path.is_dir():
            candidates = sorted(path.rglob("*"))
        elif path.is_file() and path.suffix.lower() in suffixes:
            candidates = [path]
        else:
            raise InputError(f"找不到可读文件或文件类型不受支持：{path}")
        for candidate in candidates:
            if candidate.is_file() and candidate.suffix.lower() in suffixes:
                found.setdefault(candidate.resolve(), candidate)
    if not found:
        raise InputError("没有找到符合格式的输入文件")
    return list(found.values())


@contextmanager
def session_lock(directory):
    """Release the OS lock automatically if a process is interrupted."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".style-dna.lock").open("a+b") as handle:
        if not handle.tell():
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def command(main):
    try:
        return main() or 0
    except (InputError, OSError, UnicodeError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2

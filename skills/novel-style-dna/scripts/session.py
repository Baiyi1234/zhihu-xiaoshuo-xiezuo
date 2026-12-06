"""Version-independent state and safeguards shared by the session commands."""

import re
from pathlib import Path

from common import ALGORITHM_VERSION, MODES, InputError, object_json, sha, write_text

STATE_VERSION = 1
HASH_PATTERN = re.compile("[a-f0-9]{64}")
PARAGRAPH_PATTERN = re.compile(r"p[0-9]{6,}")


def load_state(path):
    value = object_json(path)
    if value.get("state_version") != STATE_VERSION or value.get("algorithm_version") != ALGORITHM_VERSION:
        raise InputError("会话状态版本不兼容")
    if value.get("mode") not in MODES:
        raise InputError("会话模式无效")
    for key in ("paragraphs", "completed_chapters", "completed_revision_tasks", "pending_revision_tasks", "revision_history"):
        if not isinstance(value.get(key), list):
            raise InputError(f"会话状态字段 {key} 应为数组")
    if not isinstance(value.get("versions"), dict):
        raise InputError("会话的 versions 应为对象")
    if not isinstance(value.get("revision_rounds"), dict):
        raise InputError("会话的 revision_rounds 应为对象")
    if any(type(count) is not int or count < 0 for count in value["revision_rounds"].values()):
        raise InputError("修改轮次应为非负整数")
    next_id = value.get("next_paragraph_id")
    if type(next_id) is not int or next_id < 1:
        raise InputError("next_paragraph_id 应为正整数")
    seen = set()
    for paragraph in value["paragraphs"]:
        if not isinstance(paragraph, dict):
            raise InputError("会话中的段落记录应为对象")
        ident = paragraph.get("paragraph_id", "")
        digest = paragraph.get("original_text_hash", "")
        if not isinstance(ident, str) or not PARAGRAPH_PATTERN.fullmatch(ident):
            raise InputError("会话包含无效段落 ID")
        if not isinstance(digest, str) or not HASH_PATTERN.fullmatch(digest):
            raise InputError("会话包含无效段落哈希")
        if ident in seen or int(ident[1:]) >= next_id:
            raise InputError("会话中的段落 ID 重复或超过计数器")
        seen.add(ident)
    return value


def initial_state(mode, profile_id=None):
    return {
        "state_version": STATE_VERSION, "algorithm_version": ALGORITHM_VERSION,
        "mode": mode, "profile_id": profile_id, "current_version": None, "checked_version": None,
        "completed_chapters": [], "active_paragraph": None, "paragraphs": [], "next_paragraph_id": 1,
        "completed_revision_tasks": [], "pending_revision_tasks": [], "revision_rounds": {},
        "last_report": None, "revision_history": [], "versions": {},
    }


def relative_ref(path, base):
    try:
        return Path(path).resolve().relative_to(Path(base).resolve()).as_posix()
    except ValueError:
        return str(Path(path).resolve())


def version_path(root, digest):
    if not isinstance(digest, str) or not HASH_PATTERN.fullmatch(digest):
        raise InputError("版本必须是完整的 64 字符 SHA-256")
    return Path(root) / "versions" / f"v-{digest}.md"


def snapshot(root, body):
    digest = sha(body)
    path = version_path(root, digest)
    if path.exists():
        if path.read_text(encoding="utf-8") != body:
            raise InputError(f"版本快照内容与其哈希不符：{path.name}")
    else:
        write_text(path, body)
    return digest, path

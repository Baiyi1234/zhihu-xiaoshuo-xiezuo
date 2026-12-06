"""Read a manuscript and maintain source-aligned chapter, scene and paragraph locators."""

import re
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from common import InputError, sha

SUFFIXES = {".txt", ".md", ".markdown", ".docx"}
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)\s*#*\s*$")
LABEL = re.compile(r"^(?:第[零〇一二三四五六七八九十百千\d]+[章节回卷幕](?=\s|[：:、.]|$).{0,55}|[0-9]{1,3}[.、．]?)$")
SCENE = re.compile(r"^(?:[-*_·][ \t]*){3,}$|^场景[ \t]*[一二三四五六七八九十\d]+(?:[：:、 ].{0,50})?$")
TERMINAL = re.compile(r"""[。！？!?…]+[.。！？!?…]*[”」』’"]*|\.{2,}[”」』’"]*|(?<!\d)\.(?!\d)[”」』’"]*|\.(?=\s|$)""")
QUOTE_PAIRS = {"“": "”", "「": "」", "『": "』", "‘": "’", '"': '"'}
DASH_TURN = re.compile(r"(?m)^\s*(?:[—–]{1,2}|--)(?=\s*\S)\s*(.+)$")
WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def han(char):
    codepoint = ord(char)
    return 0x3400 <= codepoint <= 0x9FFF or 0x20000 <= codepoint <= 0x323AF or 0xF900 <= codepoint <= 0xFAFF


def body_chars(text):
    return "".join(char for char in text if char.isalnum())


def plain(text):
    text = re.sub(r"!?\[([^\]\n]*)\]\([^)\n]+\)", r"\1", text)
    text = re.sub(r"^\s*>\s?", "", text, flags=re.M)
    text = re.sub(r"[*_~]{2,}|" + chr(96), "", text)
    return text


def from_docx(path):
    try:
        with ZipFile(path) as archive:
            entry = archive.getinfo("word/document.xml")
            if entry.file_size > 32 * 1024 * 1024:
                raise InputError(f"DOCX 正文 XML 超过 32 MiB：{path}")
            root = ElementTree.fromstring(archive.read(entry))
    except (BadZipFile, KeyError, ElementTree.ParseError) as error:
        raise InputError(f"无法解析 DOCX：{path}") from error
    lines = []
    for paragraph in root.iter(f"{WORD_NS}p"):
        words = [element.text or "" for element in paragraph.iter(f"{WORD_NS}t")]
        line = "".join(words).strip()
        if not line:
            continue
        style = paragraph.find(f"{WORD_NS}pPr/{WORD_NS}pStyle")
        name = "" if style is None else style.get(f"{WORD_NS}val", "")
        header = re.search(r"(?:Heading|标题)\s*([1-6])", name, re.IGNORECASE)
        if header:
            line = "#" * int(header.group(1)) + " " + line
        lines.append(line)
    return "\n\n".join(lines) + "\n"


def read_source(path):
    path = Path(path)
    if path.suffix.lower() not in SUFFIXES:
        raise InputError(f"支持 UTF-8 TXT、Markdown、DOCX：{path}")
    if path.suffix.lower() == ".docx":
        return from_docx(path)
    return path.read_text(encoding="utf-8-sig")


@dataclass
class Paragraph:
    id: str
    chapter: str
    scene: str
    line: int
    start: int
    end: int
    text: str
    digest: str

    def locator(self, include_text=False):
        record = {
            "paragraph_id": self.id,
            "original_text_hash": self.digest,
            "chapter_id": self.chapter,
            "scene_id": self.scene,
            "line": self.line,
            "range": [self.start, self.end],
        }
        if include_text:
            record["text"] = self.text
        return record


@dataclass
class Document:
    text: str
    paragraphs: list
    chapters: dict
    scenes: dict
    version: str
    next_id: int

    def layout(self):
        return {
            "chapters": self.chapters,
            "scenes": self.scenes,
            "paragraphs": [paragraph.locator() for paragraph in self.paragraphs],
        }


def _paragraphs(text):
    chapter = "c001"
    scene_count = 1
    chapters = {chapter: {"title": "开篇", "heading_line": None}}
    scenes = {"c001-s001": {"chapter_id": chapter, "heading_line": None, "title": "开篇"}}
    scene = "c001-s001"
    rows = []
    offset = 0
    chapter_has_body = False
    fenced = False
    lines = text.splitlines(keepends=True)
    # A Markdown front matter block requires both a closing fence and a field.
    front_end = 0
    if lines and lines[0].strip() == "---":
        close = next((i for i, line in enumerate(lines[1:80], 2)
                      if line.strip() in {"---", "..."}), 0)
        if close and any(re.match(r"^[\w-]+\s*:", line) for line in lines[1:close - 1]):
            front_end = close
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        start = offset + len(raw) - len(raw.lstrip())
        offset += len(raw)
        if number <= front_end:
            continue
        if line.startswith(chr(96) * 3) or line.startswith("~~~"):
            fenced = not fenced
            continue
        if fenced or not line:
            continue
        header = HEADING.fullmatch(line)
        new_chapter = (header and len(header[1]) <= 2 and not header[2].startswith("场景")) or LABEL.fullmatch(line)
        if new_chapter:
            if chapter_has_body:
                chapter = f"c{len(chapters) + 1:03}"
                chapter_has_body = False
            chapters[chapter] = {"title": header[2] if header else line, "heading_line": number}
            scene_count = 1
            scene = f"{chapter}-s001"
            scenes[scene] = {"chapter_id": chapter, "heading_line": number,
                             "title": chapters[chapter]["title"]}
        elif header or SCENE.fullmatch(line):
            scene_count += 1
            scene = f"{chapter}-s{scene_count:03}"
            scenes[scene] = {"chapter_id": chapter, "heading_line": number,
                             "title": header[2] if header else line}
        elif body_chars(plain(line)):
            rows.append(Paragraph("", chapter, scene, number, start, start + len(line), line, sha(line)))
            chapter_has_body = True
    return rows, chapters, scenes


def parse(text, previous=(), next_id=1):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    rows, chapters, scenes = _paragraphs(text)
    old_hashes = [item["original_text_hash"] for item in previous]
    new_hashes = [item.digest for item in rows]
    matcher = SequenceMatcher(None, old_hashes, new_hashes, autojunk=False)
    used = set()
    replacements = []
    for operation, old_start, old_end, start, end in matcher.get_opcodes():
        if operation == "equal":
            for old, new in zip(previous[old_start:old_end], rows[start:end]):
                new.id = old["paragraph_id"]
                used.add(new.id)
        elif operation == "replace":
            replacements.append((old_start, old_end, start, end))
    available = {item["original_text_hash"]: item["paragraph_id"] for item in previous
                 if item["paragraph_id"] not in used}
    old_counts, new_counts = Counter(old_hashes), Counter(new_hashes)
    for row in rows:
        if not row.id and old_counts[row.digest] == new_counts[row.digest] == 1 and row.digest in available:
            row.id = available[row.digest]
            used.add(row.id)
    # A single edited paragraph keeps its slot. Exact matches take priority.
    for old_start, old_end, start, end in replacements:
        old = [item for item in previous[old_start:old_end] if item["paragraph_id"] not in used]
        new = [item for item in rows[start:end] if not item.id]
        if len(old) == len(new):
            for former, current in zip(old, new):
                current.id = former["paragraph_id"]
    for row in rows:
        if not row.id:
            row.id = f"p{next_id:06}"
            next_id += 1
    return Document(text, rows, chapters, scenes, sha(text), next_id)


def sentences(text):
    start = 0
    spans = []
    for match in TERMINAL.finditer(text):
        end = match.end()
        part = text[start:end]
        if body_chars(part):
            spans.append((start + len(part) - len(part.lstrip()), end, part.strip()))
        start = end
    part = text[start:]
    if body_chars(part):
        spans.append((start + len(part) - len(part.lstrip()), len(text.rstrip()), part.strip()))
    return spans


def quoted_spans(text):
    """Match outer quotes, retaining nested punctuation and original character offsets."""
    stack = []
    found = []
    for index, char in enumerate(text):
        if stack and char == stack[-1][0]:
            _, start = stack.pop()
            if not stack and index > start + 1:
                found.append((start + 1, index, text[start]))
        elif char in QUOTE_PAIRS:
            # An unfinished quotation at a paragraph edge is retained until a pair closes.
            stack.append((QUOTE_PAIRS[char], index))
    return found

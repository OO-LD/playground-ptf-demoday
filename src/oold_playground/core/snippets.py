"""Snippet definitions, insertion into parsed documents, and color blocks.

Insertion works on the parsed document, never on the text at a cursor.

Key order. A snippet carries a `place` list that gives the order of the top level keys:
  instances: `$schema`, `id`, then all other keys
  schemas:   `$schema`, `$id`, `@context`, `title`, `type`, `required`, `properties`, then all other keys
A new top level key goes before the first existing key that comes later in `place`. Keys that are
not listed count as later than all listed keys, so a new unlisted key is appended at the end and
a new listed key goes before them. Existing keys keep their order. Keys inside dictionaries are
appended in the order of the snippet content.

Merging. Dictionaries in the snippet content merge into existing dictionaries (for example a
mapping into an existing `@context`). Any other existing key is kept unchanged, so a second
insert changes nothing.

Color blocks are tuples `(start_line, end_line, color)` with 1-based inclusive lines.
"""

import copy
import difflib
from collections.abc import Sequence

from .. import data
from . import documents

Block = tuple[int, int, str]
Path = tuple[str, ...]


def all_snippets() -> list[dict]:
    return data.snippet_definitions()


def get(snippet_id: str) -> dict:
    for snippet in all_snippets():
        if snippet["id"] == snippet_id:
            return snippet
    raise KeyError(snippet_id)


def _plan(doc: dict, content: dict, prefix: Path = ()) -> list[Path]:
    """Paths of the content that the document does not have yet."""
    missing: list[Path] = []
    for key, value in content.items():
        path = prefix + (key,)
        if key not in doc:
            missing.append(path)
        elif isinstance(value, dict) and isinstance(doc[key], dict):
            missing.extend(_plan(doc[key], value, path))
    return missing


def is_present(doc: dict, snippet: dict) -> bool:
    """True when the document already contains all keys of the snippet content."""
    return not _plan(doc, snippet["content"])


def _merge(doc: dict, content: dict) -> None:
    for key, value in content.items():
        if key not in doc:
            doc[key] = copy.deepcopy(value)
        elif isinstance(value, dict) and isinstance(doc[key], dict):
            _merge(doc[key], value)


def _place_top_level(doc: dict, content: dict, place: Sequence[str]) -> dict:
    """Copy of doc where the new top level keys of content sit at their place."""
    rank = {key: i for i, key in enumerate(place)}
    later = len(place)
    items = list(doc.items())
    for key, value in content.items():
        if key in doc:
            continue
        index = len(items)
        for i, (existing, _) in enumerate(items):
            if rank.get(existing, later) > rank.get(key, later):
                index = i
                break
        items.insert(index, (key, copy.deepcopy(value)))
    return dict(items)


def insert(doc: dict, snippet: dict) -> tuple[dict, list[Path]]:
    """Insert the snippet content. Return the new document and the inserted paths."""
    content = snippet["content"]
    paths = _plan(doc, content)
    if not paths:
        return copy.deepcopy(doc), []
    new = _place_top_level(copy.deepcopy(doc), content, snippet.get("place", ()))
    _merge(new, content)
    return new, paths


def color_blocks(text: str, fmt: str, paths: Sequence[Path], color: str) -> list[Block]:
    """Color blocks for the lines of the inserted paths in the dumped text."""
    blocks = []
    for path in paths:
        start, end = documents.line_range_of(text, fmt, list(path))
        blocks.append((start, end, color))
    return normalize_blocks(blocks)


def normalize_blocks(blocks: Sequence[Block]) -> list[Block]:
    """Sort blocks and join overlapping or adjacent blocks of the same color."""
    result: list[Block] = []
    for start, end, color in sorted(blocks):
        if result and result[-1][2] == color and start <= result[-1][1] + 1:
            result[-1] = (result[-1][0], max(result[-1][1], end), color)
        else:
            result.append((start, end, color))
    return result


def paint_blocks(existing: Sequence[Block], new: Sequence[Block]) -> list[Block]:
    """Add new blocks over existing ones. Where they overlap, the new color wins."""
    colors: dict[int, str] = {}
    for start, end, color in existing:
        for line in range(start, end + 1):
            colors[line] = color
    for start, end, color in new:
        for line in range(start, end + 1):
            colors[line] = color
    result: list[Block] = []
    for line in sorted(colors):
        color = colors[line]
        if result and result[-1][2] == color and result[-1][1] == line - 1:
            result[-1] = (result[-1][0], line, color)
        else:
            result.append((line, line, color))
    return result


def remap_blocks(old_text: str, new_text: str, blocks: Sequence[Block]) -> list[Block]:
    """Move blocks to their lines in the new text. Lines are matched by a diff of the two texts.

    A block keeps the span between its first and last matched line, so lines that were inserted
    inside a block become part of it. A block without any matched line is dropped."""
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    mapping: dict[int, int] = {}
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    for tag, i1, i2, j1, _ in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                mapping[i1 + offset + 1] = j1 + offset + 1
    result = []
    for start, end, color in blocks:
        mapped = [mapping[line] for line in range(start, end + 1) if line in mapping]
        if mapped:
            result.append((min(mapped), max(mapped), color))
    return normalize_blocks(result)


def apply(text: str, fmt: str, snippet: dict, blocks: Sequence[Block]) -> tuple[str, list[Block]]:
    """Insert a snippet into a document text. Return the new text and the new color blocks.

    Existing blocks move with the text. If the content is present already, nothing changes.
    Raises DocumentError when the text has a syntax error."""
    doc = documents.parse(text, fmt)
    new_doc, paths = insert(doc, snippet)
    if not paths:
        return text, list(blocks)
    new_text = documents.dump(new_doc, fmt)
    moved = remap_blocks(text, new_text, blocks)
    added = color_blocks(new_text, fmt, paths, snippet["color"])
    return new_text, paint_blocks(moved, added)

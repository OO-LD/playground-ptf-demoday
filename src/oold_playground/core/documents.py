"""Parse and serialize YAML and JSON documents, and find lines of key paths.

Both formats are read through PyYAML node marks for line lookup (JSON is a subset of YAML).
Key order is kept: parse returns dicts in document order and dump does not sort.
"""

import json
from collections.abc import Sequence

import yaml

FORMATS = ("yaml", "json")


class DocumentError(ValueError):
    """Syntax error in a document, with the 1-based line number of the error."""

    def __init__(self, message: str, line: int = 1):
        super().__init__(message)
        self.message = message
        self.line = line


def parse(text: str, fmt: str) -> dict:
    """Parse text into a dict. Raise DocumentError for syntax errors and non-object documents."""
    if fmt == "json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise DocumentError(e.msg, e.lineno) from e
    elif fmt == "yaml":
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as e:
            mark = getattr(e, "problem_mark", None)
            problem = getattr(e, "problem", None) or str(e)
            raise DocumentError(problem, mark.line + 1 if mark else 1) from e
    else:
        raise ValueError(f"unknown format: {fmt}")
    if not isinstance(data, dict):
        raise DocumentError("The document must be an object", 1)
    return data


def dump(data: dict, fmt: str) -> str:
    """Serialize a dict. YAML keeps key order, JSON uses indent 2. The text ends with a newline."""
    if fmt == "json":
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if fmt == "yaml":
        return yaml.safe_dump(
            data, sort_keys=False, allow_unicode=True, default_flow_style=False, width=10**6
        )
    raise ValueError(f"unknown format: {fmt}")


def _lookup(root: yaml.Node, path: Sequence[str | int]):
    """Return (key_node, value_node) of the deepest part of path that exists.

    key_node is None for the root and for sequence items. The second value tells whether the
    whole path was found.
    """
    key_node, node = None, root
    for part in path:
        if isinstance(node, yaml.MappingNode) and isinstance(part, str):
            for k, v in node.value:
                if k.value == part:
                    key_node, node = k, v
                    break
            else:
                return key_node, node, False
        elif isinstance(node, yaml.SequenceNode) and isinstance(part, int) and 0 <= part < len(node.value):
            key_node, node = None, node.value[part]
        else:
            return key_node, node, False
    return key_node, node, True


def _compose(text: str) -> yaml.Node | None:
    try:
        return yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError:
        return None


def line_of(text: str, fmt: str, path: Sequence[str | int]) -> int:
    """1-based line of the key (or sequence item) at path. If the path does not exist, the line of
    the deepest existing ancestor. Returns 1 for an empty path or an unparsable text."""
    root = _compose(text)
    if root is None:
        return 1
    key_node, node, _ = _lookup(root, path)
    return (key_node or node).start_mark.line + 1


def line_range_of(text: str, fmt: str, path: Sequence[str | int]) -> tuple[int, int]:
    """1-based inclusive (start, end) lines of the key at path, including its whole value.

    Trailing blank lines are not part of the range."""
    root = _compose(text)
    lines = text.splitlines()
    if root is None or not path:
        return 1, max(len(lines), 1)
    key_node, node, _ = _lookup(root, path)
    start = (key_node or node).start_mark.line + 1
    end_mark = node.end_mark
    end = end_mark.line if end_mark.column == 0 else end_mark.line + 1
    end = min(end, len(lines))
    while end > start and not lines[end - 1].strip():
        end -= 1
    return start, max(end, start)

"""Rich text of the guide cards and the snippet notes."""

import html
import re

_CODE = re.compile(r"`([^`]*)`")
_LINK = re.compile(r"\[([^\[\]]*)\]\((https?://[^\s()]+)\)")


def rich_text(text: str) -> str:
    """Escaped text, with each pair of backticks `x` as <code>x</code> and each [label](http(s)://url)
    as a link that opens in a new tab. A single backtick, an unmatched bracket and a URL with another
    scheme stay as they are."""
    escaped = html.escape(text)
    coded = _CODE.sub(r"<code>\1</code>", escaped)
    return _LINK.sub(r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', coded)

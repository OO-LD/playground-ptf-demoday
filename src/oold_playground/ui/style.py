"""Small helpers for colors and badges shared by the UI modules."""

import html


def text_color(background: str) -> str:
    """Black or white, whichever is more readable on the background color (#rrggbb)."""
    r, g, b = (int(background[i : i + 2], 16) for i in (1, 3, 5))
    return "#000000" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"


def badge_html(number: int | str) -> str:
    """Round badge with a step number."""
    return (
        '<span style="display:inline-block;min-width:26px;height:26px;line-height:26px;'
        "border-radius:13px;background:#333;color:#fff;text-align:center;font-weight:bold;"
        f'font-family:sans-serif">{html.escape(str(number))}</span>'
    )

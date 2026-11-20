"""Small helpers for colors and badges shared by the UI modules."""

import html


def text_color(background: str) -> str:
    """Black or white, whichever is more readable on the background color (#rrggbb)."""
    r, g, b = (int(background[i : i + 2], 16) for i in (1, 3, 5))
    return "#000000" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"


# Highlight of the control of the next step: an outline that pulses. A widget gets the class
# NEXT_CLASS and this stylesheet (the widgets are in shadow DOM, so a page stylesheet does not reach).
NEXT_CLASS = "pl-next"
HIGHLIGHT_CSS = """
:host(.pl-next) {
  outline: 3px solid #ff6a00;
  outline-offset: 2px;
  border-radius: 6px;
  animation: pl-pulse 1.8s ease-in-out infinite;
}
@keyframes pl-pulse {
  0%, 100% { outline-color: #ff6a00; }
  50% { outline-color: #ffc999; }
}
"""


def badge_html(number: int | str, done: bool = False, check_color: str = "#1a7f37") -> str:
    """Round badge with a step number, and a check mark next to it when the step is done."""
    badge = (
        '<span style="display:inline-block;min-width:26px;height:26px;line-height:26px;'
        "border-radius:13px;background:#333;color:#fff;text-align:center;font-weight:bold;"
        f'font-family:sans-serif">{html.escape(str(number))}</span>'
    )
    if not done:
        return badge
    return (
        badge
        + f'<span class="pl-check" style="color:{check_color};font:bold 20px sans-serif;margin-left:3px;'
        'vertical-align:-1px">✓</span>'
    )

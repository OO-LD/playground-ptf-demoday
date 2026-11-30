"""Guide panel at the top of the page: the next step, what to click and what to observe."""

import html

import panel as pn

from ..core import guide
from ..core.state import PlaygroundState


def _progress_html(done: frozenset[int], current: int | None) -> str:
    items = []
    for number in range(1, guide.STEP_COUNT + 1):
        finished = number in done
        background = "#1a7f37" if finished else ("#ff6a00" if number == current else "#c8ccd0")
        color = "#ffffff" if finished or number == current else "#333333"
        label = "✓" if finished else str(number)
        items.append(
            f'<span style="display:inline-block;width:24px;height:24px;line-height:24px;border-radius:50%;'
            f"background:{background};color:{color};text-align:center;font-weight:bold;font-size:14px;"
            f'margin-right:5px">{label}</span>'
        )
    return "".join(items)


def _tasks_html(tasks) -> str:
    if not tasks:
        return ""
    items = []
    for text, finished in tasks:
        if finished is None:
            items.append(f"<li>{html.escape(text)}</li>")
        else:
            mark = "✅" if finished else "⬜"
            state = "done" if finished else "open"
            items.append(
                f'<li class="pl-task" data-state="{state}" style="list-style:none;margin-left:-20px">'
                f"{mark} {html.escape(text)}</li>"
            )
    return f'<ul style="margin:2px 0 4px 0;padding-left:24px">{"".join(items)}</ul>'


def guide_html(state: PlaygroundState) -> str:
    current = guide.guide_for(state)
    done = guide.completed_step_numbers(state)
    return (
        f'<div id="pl-guide" data-key="{current.key}" data-step="{current.step or ""}" '
        'style="font:15px/1.5 sans-serif;color:#1f2328;background:#eef6ff;border:1px solid #b6d4f5;'
        'border-left:6px solid #1f5fd6;border-radius:6px;padding:8px 14px">'
        f'<div style="margin-bottom:4px">{_progress_html(done, current.step)}'
        f'<b style="font-size:17px;vertical-align:2px;margin-left:6px">{html.escape(current.heading)}</b></div>'
        + (f"<div><b>What to do:</b> {html.escape(current.click)}</div>" if current.click else "")
        + _tasks_html(current.tasks)
        + f"<div><b>What you will see:</b> {html.escape(current.observe)}</div>"
        "</div>"
    )


class GuidePanel:
    """Shows the guide of the state. `render(state)` only sets the text."""

    def __init__(self):
        self.pane = pn.pane.HTML("", margin=(0, 15, 8, 15), sizing_mode="stretch_width")

    @property
    def view(self):
        return self.pane

    def render(self, state: PlaygroundState) -> None:
        text = guide_html(state)
        if self.pane.object != text:
            self.pane.object = text

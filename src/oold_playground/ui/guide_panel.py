"""Guide panel at the top of the page: the next step, what to click and what to observe."""

import html

import panel as pn

from ..core import guide
from ..core.state import PlaygroundState
from .rich_text import rich_text


def _primer_html(current) -> str:
    sections = "".join(
        f"<details><summary>{rich_text(title)}</summary>"
        f'<ul style="margin:2px 0 4px 0;padding-left:24px">{"".join(f"<li>{rich_text(item)}</li>" for item in items)}</ul>'
        "</details>"
        for title, items in current.sections
    )
    return f"<div>{rich_text(current.intro)}</div>{sections}"


def _progress_html(done: frozenset[int], current: int | None) -> str:
    items = []
    for number in range(0, guide.STEP_COUNT + 1):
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
            items.append(f"<li>{rich_text(text)}</li>")
        else:
            mark = "✅" if finished else "⬜"
            state = "done" if finished else "open"
            items.append(
                f'<li class="pl-task" data-state="{state}" style="list-style:none;margin-left:-20px">'
                f"{mark} {rich_text(text)}</li>"
            )
    return f'<ul style="margin:2px 0 4px 0;padding-left:24px">{"".join(items)}</ul>'


def guide_html(state: PlaygroundState, key: str | None = None) -> str:
    """The card of the next step, or of the step `key` when browsing. The badges always show the state."""
    current = guide.guide_for(state, key)
    done = guide.completed_step_numbers(state)
    next_step = guide.guide_for(state).step
    return (
        f'<div id="pl-guide" data-key="{current.key}" data-step="{"" if current.step is None else current.step}" '
        'style="font:15px/1.5 sans-serif;color:#1f2328;background:#eef6ff;border:1px solid #b6d4f5;'
        'border-left:6px solid #1f5fd6;border-radius:6px;padding:8px 80px 8px 14px">'
        f'<div style="margin-bottom:4px">{_progress_html(done, None if current.key == guide.PRIMER else next_step)}'
        f'<b style="font-size:17px;vertical-align:2px;margin-left:6px">{html.escape(current.heading)}</b></div>'
        + (_primer_html(current) if current.key == guide.PRIMER else "")
        + (f"<div><b>What to do:</b> {rich_text(current.click)}</div>" if current.click else "")
        + _tasks_html(current.tasks)
        + (f"<div><b>What you will see:</b> {rich_text(current.observe)}</div>" if current.observe else "")
        + "</div>"
    )


class GuidePanel:
    """Shows the guide of the state. `render(state)` shows the card of the current step. The buttons
    "<" and ">" in the top right corner of the card browse the cards without changing the state."""

    def __init__(self):
        self._state: PlaygroundState | None = None
        self._index: int | None = None  # position in guide.CARD_ORDER of the shown card
        self._left_primer = False  # True once the visitor browsed away from the primer
        self.pane = pn.pane.HTML("", margin=(0, 15, 8, 15), sizing_mode="stretch_width")
        self.previous = pn.widgets.Button(name="<", width=34, margin=0)
        self.next = pn.widgets.Button(name=">", width=34, margin=0)
        self.previous.on_click(lambda event: self.browse(-1))
        self.next.on_click(lambda event: self.browse(1))
        buttons = pn.Row(
            self.previous,
            self.next,
            margin=0,
            styles={"position": "absolute", "top": "8px", "right": "22px", "z-index": "5"},
        )
        self._view = pn.Column(self.pane, buttons, margin=0, sizing_mode="stretch_width", styles={"position": "relative"})

    @property
    def view(self):
        return self._view

    def browse(self, step: int) -> None:
        """Show the card `step` positions further (-1 previous, 1 next). Stops at the ends."""
        if self._state is None or self._index is None:
            return
        index = self._index + step
        if 0 <= index < len(guide.CARD_ORDER):
            if self._index == 0:
                self._left_primer = True
            self._show(index)

    def _show(self, index: int) -> None:
        self._index = index
        text = guide_html(self._state, guide.CARD_ORDER[index])
        if self.pane.object != text:
            self.pane.object = text
        self.previous.disabled = index == 0
        self.next.disabled = index == len(guide.CARD_ORDER) - 1

    def render(self, state: PlaygroundState) -> None:
        if self._state is not None and state == self._state and self._index is not None:
            return
        self._state = state
        if state.completed_steps or self._left_primer:
            self._show(guide.CARD_ORDER.index(guide.next_key(state)))
        else:
            self._show(0)

"""Snippet card: step number, colored header, read-only snippet text, insert button, fixed note."""

import html

import panel as pn

from .. import data
from ..core import documents, snippets, validation
from ..core.state import PlaygroundState
from .editor_card import validation_result
from .rich_text import rich_text
from .style import HIGHLIGHT_CSS, badge_html, text_color

TITLES = {"context": "JSON-LD context snippet", "json_schema": "JSON Schema snippet"}


def code_box_html(text: str, color: str) -> str:
    """Full width light code box. The text has the color of the block that the snippet creates."""
    return (
        f'<pre class="pl-snippet-code" style="margin:0;width:100%;box-sizing:border-box;padding:8px 12px;'
        f"background:#f6f8fa;border:1px solid #d0d7de;border-radius:4px;color:{color};"
        f'font:13px/1.45 Consolas,Menlo,monospace;white-space:pre;overflow-x:auto">{html.escape(text)}</pre>'
    )


class SnippetCard:
    """Collapsed card with the snippet content and a "Insert snippet to schema" button.

    on_insert(snippet_id) is called when the visitor clicks the button. on_toggle(snippet_id, expanded)
    is called when the visitor expands or collapses the card. render(state) calls none of them."""

    def __init__(self, snippet_id: str, on_insert, on_toggle=None):
        self.snippet_id = snippet_id
        self._on_toggle = on_toggle
        self._rendering = False
        snippet = snippets.get(snippet_id)
        self.target = snippet["target"]
        text = documents.dump(snippet["content"], "yaml")
        note = data.notes()[snippet_id]
        self.button = pn.widgets.Button(
            name="Insert snippet to schema", button_type="primary", width=200, stylesheets=[HIGHLIGHT_CSS]
        )
        self.button.on_click(lambda event: on_insert(snippet_id))
        self.step = snippet["step"]
        self._text_color = text_color(snippet["color"])
        self.header = pn.pane.HTML(self._header_html(False), margin=0, sizing_mode="stretch_width")
        header = self.header
        self.card = pn.Card(
            pn.pane.HTML(code_box_html(text, snippet["color"]), margin=(0, 10), sizing_mode="stretch_width"),
            self.button,
            pn.pane.HTML(f"<p style='margin:0'>{rich_text(note)}</p>", margin=(0, 10), sizing_mode="stretch_width"),
            header=header,
            header_background=snippet["color"],
            header_color=text_color(snippet["color"]),
            collapsed=True,
            sizing_mode="stretch_width",
            margin=(5, 5),
            stylesheets=[HIGHLIGHT_CSS],
        )
        self.card.param.watch(self._collapsed_changed, "collapsed")

    def _collapsed_changed(self, event) -> None:
        if self._rendering or self._on_toggle is None:
            return
        self._on_toggle(self.snippet_id, not event.new)

    def _header_html(self, done: bool) -> str:
        return (
            f'<div style="text-align:left;color:{self._text_color}">'
            f"{badge_html(self.step, done, self._text_color)} <b>{TITLES[self.snippet_id]}</b></div>"
        )

    @property
    def view(self):
        return self.card

    def render(self, state: PlaygroundState) -> None:
        """The button is disabled while the target document has a syntax error."""
        done = self.snippet_id in state.completed_steps
        header = self._header_html(done)
        if self.header.object != header:
            self.header.object = header
        disabled = validation_result(state, self.target).kind == validation.SYNTAX_ERROR
        if self.button.disabled != disabled:
            self.button.disabled = disabled
        collapsed = self.snippet_id not in state.expanded_snippets
        if self.card.collapsed != collapsed:
            self._rendering = True
            try:
                self.card.collapsed = collapsed
            finally:
                self._rendering = False

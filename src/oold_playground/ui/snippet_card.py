"""Snippet card: step number, colored header, read-only snippet text, insert button, fixed note."""

import html

import panel as pn

from .. import data
from ..core import documents, snippets, validation
from ..core.state import PlaygroundState
from .editor_card import validation_result
from .style import badge_html, text_color

TITLES = {"context": "JSON-LD context snippet", "json_schema": "JSON Schema snippet"}


def code_box_html(text: str, color: str) -> str:
    """Full width light code box. The text has the color of the block that the snippet creates."""
    return (
        f'<pre class="pl-snippet-code" style="margin:0;width:100%;box-sizing:border-box;padding:8px 12px;'
        f"background:#f6f8fa;border:1px solid #d0d7de;border-radius:4px;color:{color};"
        f'font:13px/1.45 Consolas,Menlo,monospace;white-space:pre;overflow-x:auto">{html.escape(text)}</pre>'
    )


class SnippetCard:
    """Collapsed card with the snippet content and a "Copy & insert" button.

    on_insert(snippet_id) is called when the visitor clicks the button."""

    def __init__(self, snippet_id: str, on_insert):
        self.snippet_id = snippet_id
        snippet = snippets.get(snippet_id)
        self.target = snippet["target"]
        text = documents.dump(snippet["content"], "yaml")
        note = data.notes()[snippet_id]
        self.button = pn.widgets.Button(name="Copy & insert", button_type="primary", width=140)
        self.button.on_click(lambda event: on_insert(snippet_id))
        header = pn.pane.HTML(
            f'<div style="text-align:left;color:{text_color(snippet["color"])}">'
            f"{badge_html(snippet['step'])} <b>{TITLES[snippet_id]}</b></div>",
            margin=0,
            sizing_mode="stretch_width",
        )
        self.card = pn.Card(
            pn.pane.HTML(code_box_html(text, snippet["color"]), margin=(0, 10), sizing_mode="stretch_width"),
            self.button,
            pn.pane.Markdown(note, margin=(0, 10)),
            header=header,
            header_background=snippet["color"],
            header_color=text_color(snippet["color"]),
            collapsed=True,
            sizing_mode="stretch_width",
            margin=(5, 5),
        )

    @property
    def view(self):
        return self.card

    def render(self, state: PlaygroundState) -> None:
        """The button is disabled while the target document has a syntax error."""
        disabled = validation_result(state, self.target).kind == validation.SYNTAX_ERROR
        if self.button.disabled != disabled:
            self.button.disabled = disabled

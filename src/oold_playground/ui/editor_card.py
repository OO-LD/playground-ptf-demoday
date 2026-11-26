"""Editor card: header with title and color, Monaco editor, YAML/JSON switch, validation line."""

import panel as pn
from playground_widgets import DecoratedMonacoEditor

from .. import data
from ..core import documents, graph_model, validation
from ..core.state import PlaygroundState
from .style import text_color

TITLES = {
    "person_instance": "Person instance",
    "person_schema": "Person schema",
    "organisation_instance": "Organisation instance",
    "organisation_schema": "Organisation schema",
}
FORMATS = {"YAML": "yaml", "JSON": "json"}
SCHEMA_EDITOR_TITLE = "Schema editor"
SCHEMA_EDITOR_COLOR = "#9aa0a6"  # neutral header color: the editor is bound to different documents
# Monaco's sticky scroll raises "Illegal value for lineNumber" when an Undo shortens the text
EDITOR_OPTIONS = {"stickyScroll": {"enabled": False}}


LINE_HEIGHT = 19  # pixels of one Monaco line at the default font size
MIN_LINES, MAX_LINES = 6, 18
EDITOR_PADDING = 10


def editor_height(text: str) -> int:
    """Editor height in pixels: follows the number of lines, between MIN_LINES and MAX_LINES."""
    lines = max(len(text.splitlines()), 1)
    return min(max(lines, MIN_LINES), MAX_LINES) * LINE_HEIGHT + EDITOR_PADDING


def validation_result(state: PlaygroundState, doc_id: str) -> validation.Result:
    """Validation of one editor document (SPEC 7.3)."""
    text, fmt = state.text(doc_id), state.fmt(doc_id)
    if doc_id in graph_model.SCHEMA_DOC_IDS:
        return validation.validate_schema_document(text, fmt)
    try:
        doc = documents.parse(text, fmt)
    except documents.DocumentError:
        return validation.validate(text, fmt, None)
    schema = graph_model.schema_for(state, doc) if isinstance(doc, dict) else None
    return validation.validate(text, fmt, schema)


def to_widget_blocks(blocks) -> list[dict]:
    return [{"start_line": s, "end_line": e, "color": c} for s, e, c in blocks]


def from_widget_blocks(decorations) -> tuple[tuple[int, int, str], ...]:
    return tuple((d["start_line"], d["end_line"], d["color"]) for d in decorations)


class EditorCard:
    """One editor document.

    on_edit(doc_id, text, decorations) is called once for each edit that the browser sends.
    on_format(doc_id, fmt) is called when the visitor clicks the other format.
    on_toggle(doc_id, expanded) is called when the visitor expands or collapses the card.
    `render(state)` sets the widgets from the state and calls none of these callbacks.

    A standalone card (`standalone=True`) is shown at all times and is bound to a document with
    `bind(doc_id, message)`. Without a document it shows the message instead of the editor. It has
    a fixed `title` and `header_color`, shows no color blocks and reports edits with no blocks.
    """

    def __init__(
        self,
        doc_id: str | None,
        on_edit,
        on_format,
        on_toggle,
        height: int | None = None,
        *,
        standalone: bool = False,
        title: str | None = None,
        header_color: str | None = None,
    ):
        self.doc_id = doc_id
        self.standalone = standalone
        self._message = ""
        self._on_edit, self._on_format, self._on_toggle = on_edit, on_format, on_toggle
        self._rendering = False
        color = header_color or data.DOC_COLORS[doc_id]
        self.editor = DecoratedMonacoEditor(
            value="", language="yaml", decorations=[], height=height or editor_height(""), sizing_mode="stretch_width",
            options=EDITOR_OPTIONS,
        )
        self.format_switch = pn.widgets.RadioButtonGroup(
            options=list(FORMATS), value="YAML", button_type="default", button_style="outline", width=140
        )
        self.validation_line = pn.pane.Markdown("", margin=(0, 10))
        self.message = pn.pane.Markdown("", margin=(0, 10), visible=False)
        self.body = pn.Column(
            pn.Row(pn.Spacer(sizing_mode="stretch_width"), self.format_switch, margin=0),
            self.editor,
            self.validation_line,
            sizing_mode="stretch_width",
            margin=0,
        )
        self.card = pn.Card(
            self.message,
            self.body,
            title=title or TITLES[doc_id],
            header_background=color,
            header_color=text_color(color),
            collapsed=not standalone,
            sizing_mode="stretch_width",
            margin=(5, 5),
        )
        self.editor.param.watch(self._value_changed, "value")
        self.format_switch.param.watch(self._format_clicked, "value")
        self.card.param.watch(self._collapsed_changed, "collapsed")

    @property
    def view(self):
        return self.card

    def bind(self, doc_id: str | None, message: str = "") -> None:
        """Bind a standalone card to a document, or to none (then it shows `message`).
        The widgets change with the next `render(state)`."""
        self.doc_id = doc_id
        self._message = message

    def _value_changed(self, event) -> None:
        if self._rendering or self.doc_id is None:
            return
        blocks = () if self.standalone else from_widget_blocks(self.editor.decorations)
        self._on_edit(self.doc_id, self.editor.value, blocks)

    def _format_clicked(self, event) -> None:
        if self._rendering or self.doc_id is None:
            return
        self._on_format(self.doc_id, FORMATS[event.new])

    def _collapsed_changed(self, event) -> None:
        if self._rendering or self.standalone:
            return
        self._on_toggle(self.doc_id, not event.new)

    def render(self, state: PlaygroundState) -> None:
        """Set the widgets from the state. Only values that differ are set."""
        self._rendering = True
        try:
            if self.doc_id is None:
                self._render_unbound()
                return
            fmt = state.fmt(self.doc_id)
            updates = {}
            if self.editor.value != state.text(self.doc_id):
                updates["value"] = state.text(self.doc_id)
            blocks = [] if self.standalone else to_widget_blocks(state.blocks(self.doc_id))
            if self.editor.decorations != blocks:
                updates["decorations"] = blocks
            height = editor_height(state.text(self.doc_id))
            if self.editor.height != height:
                updates["height"] = height
            if self.editor.language != fmt:
                updates["language"] = fmt
            if updates:
                self.editor.param.update(**updates)
            label = "YAML" if fmt == "yaml" else "JSON"
            if self.format_switch.value != label:
                self.format_switch.value = label
            result = validation_result(state, self.doc_id)
            if self.validation_line.object != result.text:
                self.validation_line.object = result.text
            self.format_switch.disabled = result.kind == validation.SYNTAX_ERROR
            if self.standalone:
                self.message.visible = False
                self.body.visible = True
                return
            collapsed = self.doc_id not in state.expanded_editors
            if self.card.collapsed != collapsed:
                self.card.collapsed = collapsed
            self.card.visible = self.doc_id in state.visible_editors
        finally:
            self._rendering = False

    def _render_unbound(self) -> None:
        if self.message.object != self._message:
            self.message.object = self._message
        self.message.visible = True
        self.body.visible = False

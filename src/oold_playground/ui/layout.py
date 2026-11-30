"""Page layout of SPEC section 4 and the buttons that depend on the state."""

import panel as pn
import param

from .. import data
from ..core import actions, guide, validation
from ..core.state import (
    STEP_ADD_MORE,
    STEP_CONTEXT,
    STEP_JSON_SCHEMA,
    STEP_LINK_BOTH,
    STEP_SCHEMA_REFERENCE,
    STEP_SECOND_NODE,
    PlaygroundState,
)
from .editor_card import EditorCard, editor_height, validation_result
from .graph_pane import GraphPane
from .guide_panel import GuidePanel
from .snippet_card import SnippetCard
from .style import HIGHLIGHT_CSS, NEXT_CLASS, badge_html

LEFT_CSS = ":host { flex: 1 1 0; min-width: 480px; }"
RIGHT_CSS = ":host { flex: 1 1 0; min-width: 480px; }"
SECTION_CSS = ":host {{ flex: {share} 1 0; min-width: 480px; }}"
DEFAULT_RATIO = 0.5


def section_css(share: float) -> str:
    return SECTION_CSS.format(share=round(share, 4))


class Splitter(pn.custom.JSComponent):
    """Vertical handle between the two sections. A drag only moves a guide line in the browser;
    `ratio` (share of the left section) is set once, when the mouse button is released."""

    ratio = param.Number(default=DEFAULT_RATIO, bounds=(0.05, 0.95))

    _esm = """
export function render({model, el}) {
  const host = el.getRootNode().host || el
  el.style.height = "100%"
  const handle = document.createElement("div")
  handle.title = "Drag to change the width of the two sections. Double click: 50/50."
  handle.style.cssText = "position:relative;width:12px;height:100%;background:#e3e3e3;cursor:col-resize;" +
    "border-left:1px solid #c8c8c8;border-right:1px solid #c8c8c8;box-sizing:border-box;"
  // Grip with six dots. It stays in the middle of the visible part of the page while it scrolls.
  const grip = document.createElement("div")
  grip.style.cssText = "position:sticky;top:calc(50vh - 22px);margin:0 auto;width:10px;height:44px;" +
    "border-radius:5px;background:#9a9a9a;display:flex;flex-direction:column;align-items:center;" +
    "justify-content:space-evenly;pointer-events:none;"
  for (let i = 0; i < 3; i++) {
    const row = document.createElement("div")
    row.style.cssText = "display:flex;gap:2px;"
    for (let j = 0; j < 2; j++) {
      const dot = document.createElement("div")
      dot.style.cssText = "width:2px;height:2px;border-radius:1px;background:#fff;"
      row.appendChild(dot)
    }
    grip.appendChild(row)
  }
  handle.appendChild(grip)
  const highlight = (on) => {
    handle.style.background = on ? "#cfe0f7" : "#e3e3e3"
    grip.style.background = on ? "#1f5fd6" : "#9a9a9a"
  }
  handle.onmouseenter = () => highlight(true)
  handle.onmouseleave = () => highlight(false)
  handle.ondblclick = () => { model.ratio = 0.5 }
  handle.onmousedown = (down) => {
    down.preventDefault()
    const left = host.previousElementSibling.getBoundingClientRect()
    const right = host.nextElementSibling.getBoundingClientRect()
    const span = right.right - left.left
    const lo = span >= 960 ? 480 / span : 0.2
    const share = (x) => Math.min(1 - lo, Math.max(lo, (x - left.left) / span))
    const guide = document.createElement("div")
    const rect = host.getBoundingClientRect()
    guide.style.cssText = "position:fixed;width:2px;background:#555;z-index:10000;pointer-events:none;" +
      "top:" + rect.top + "px;height:" + rect.height + "px;"
    const place = (x) => { guide.style.left = (left.left + share(x) * span - 1) + "px" }
    place(down.clientX)
    document.body.appendChild(guide)
    let last = down.clientX
    const move = (e) => { last = e.clientX; place(last) }
    const up = () => {
      document.removeEventListener("mousemove", move)
      document.removeEventListener("mouseup", up)
      guide.remove()
      model.ratio = share(last)
    }
    document.addEventListener("mousemove", move)
    document.addEventListener("mouseup", up)
  }
  el.appendChild(handle)
}
"""
    _stylesheets = [":host { align-self: stretch; flex: 0 0 12px; height: auto !important; }"]


# Height of a Panel button (SPEC 4). The gaps in the left column are multiples of it.
BUTTON_HEIGHT = 31
BUTTON_MARGIN = 5  # vertical margin of a Panel button, on each side
CARD_MARGIN = 5  # vertical margin of a card, on each side
# Gap between the Person schema and the snippet cards (2 buttons). Gap between the Organisation
# instance and the Organisation schema: the same as between the Person instance and the Person
# schema, where the step 1 button row sits. The spacer makes up for the margins of the two neighbors.
SNIPPET_GAP = 2 * BUTTON_HEIGHT
ORGANISATION_GAP = BUTTON_HEIGHT + 2 * BUTTON_MARGIN + 2 * CARD_MARGIN


def _gap_spacer(gap: int) -> pn.Spacer:
    """Spacer that makes the distance between the boxes above and below equal to `gap`."""
    return pn.Spacer(height=gap - 2 * CARD_MARGIN, sizing_mode="stretch_width", margin=0)


# Rough heights in pixels of the parts of the left column, to match the graph height to it
CARD_HEIGHT = 50  # a collapsed card with its margins
CARD_EXTRA = 100  # format switch and validation line of an expanded editor card
STEP_ROW_HEIGHT = 45
# Space of the right column besides the graph: buttons, summary, legend, forms
RIGHT_OVERHEAD = 460
SNIPPET_EXPANDED = 260  # an expanded snippet card, besides its collapsed height
MIN_GRAPH_HEIGHT, MAX_GRAPH_HEIGHT = 380, 640
SNIPPET_IDS = (STEP_JSON_SCHEMA, STEP_CONTEXT)


def _column_height(state: PlaygroundState, doc_ids) -> int:
    total = 0
    for doc_id in doc_ids:
        if doc_id not in state.visible_editors:
            continue
        total += CARD_HEIGHT
        if doc_id in state.expanded_editors:
            total += CARD_EXTRA + editor_height(state.text(doc_id))
    return total


def graph_height(state: PlaygroundState) -> int:
    """Graph height that matches the height of the left column. The estimate follows the boxes that
    are expanded (editors and snippet cards) and includes the gaps."""
    snippets = sum(CARD_HEIGHT + (SNIPPET_EXPANDED if s in state.expanded_snippets else 0) for s in SNIPPET_IDS)
    person = _column_height(state, data.DOC_IDS[:2]) + STEP_ROW_HEIGHT + SNIPPET_GAP + snippets
    organisation = _column_height(state, data.DOC_IDS[2:])
    if all(i in state.visible_editors for i in data.DOC_IDS[2:]):
        organisation += ORGANISATION_GAP
    left = STEP_ROW_HEIGHT + max(person, organisation)
    return max(MIN_GRAPH_HEIGHT, min(MAX_GRAPH_HEIGHT, left - RIGHT_OVERHEAD))


def _numbered(number, widget) -> tuple[pn.Row, pn.pane.HTML]:
    """The widget with its step badge, and the badge pane (to show the check mark)."""
    badge = pn.pane.HTML(badge_html(number), margin=(10, 5, 0, 5))
    return pn.Row(badge, widget, margin=0), badge


class Page:
    """All widgets of the page. `render(state, can_undo)` sets the button states only.

    The cards and the graph pane render themselves (see the controller)."""

    def __init__(
        self,
        editor_cards: dict[str, EditorCard],
        snippet_cards: dict[str, SnippetCard],
        graph: GraphPane,
        on_schema_reference,
        on_second_node,
        on_link_both,
        on_undo,
        on_reset,
        on_add_example,
    ):
        def button(label, callback, **kwargs):
            widget = pn.widgets.Button(name=label, stylesheets=[HIGHLIGHT_CSS], **kwargs)
            widget.on_click(lambda event: callback())
            return widget

        self.schema_reference = button("Insert schema reference", on_schema_reference, button_type="primary")
        self.second_node = button("Add a second node", on_second_node, button_type="primary")
        self.link_both = button("Link both", on_link_both, button_type="primary")
        self.undo = button("Undo", on_undo)
        self.reset = button("Reset", on_reset)
        self.add_person = button("Add more Persons", lambda: on_add_example("person"))
        self.add_organisation = button("Add more Organisations", lambda: on_add_example("organisation"))

        self.graph = graph
        self.snippet_cards = snippet_cards
        self.guide = GuidePanel()
        step_one, self._badge_schema_reference = _numbered(1, self.schema_reference)
        step_second, self._badge_second_node = _numbered(4, self.second_node)
        step_link, self._badge_link_both = _numbered(5, self.link_both)
        self._badge_add_more = pn.pane.HTML(badge_html(6), margin=(10, 5, 0, 5))
        top_row = pn.Row(
            step_second,
            step_link,
            pn.Spacer(sizing_mode="stretch_width"),
            self.undo,
            self.reset,
            sizing_mode="stretch_width",
            margin=(0, 0, 5, 0),
        )
        # The two snippet cards touch each other: no margin between them.
        snippet_cards["json_schema"].view.margin = (5, 5, 0, 5)
        snippet_cards["context"].view.margin = (0, 5, 5, 5)
        person_column = pn.Column(
            editor_cards["person_instance"].view,
            step_one,
            editor_cards["person_schema"].view,
            _gap_spacer(SNIPPET_GAP),
            snippet_cards["json_schema"].view,
            snippet_cards["context"].view,
            sizing_mode="stretch_width",
            margin=0,
        )
        self.organisation_column = pn.Column(
            editor_cards["organisation_instance"].view,
            _gap_spacer(ORGANISATION_GAP),
            editor_cards["organisation_schema"].view,
            sizing_mode="stretch_width",
            margin=0,
            visible=False,
        )
        left = pn.Column(
            top_row,
            pn.Row(person_column, self.organisation_column, sizing_mode="stretch_width", margin=0),
            sizing_mode="stretch_width",
            stylesheets=[LEFT_CSS],
            margin=(0, 10),
        )
        right = pn.Column(
            pn.Row(self._badge_add_more, self.add_person, self.add_organisation, margin=(0, 0, 5, 0)),
            graph.view,
            sizing_mode="stretch_width",
            stylesheets=[RIGHT_CSS],
            margin=(0, 10),
        )
        self.splitter = Splitter(margin=0, width=12, sizing_mode="stretch_height")

        def on_ratio(event) -> None:
            left.stylesheets = [section_css(event.new)]
            right.stylesheets = [section_css(1 - event.new)]

        self.splitter.param.watch(on_ratio, "ratio")
        self.view = pn.Column(
            pn.pane.Markdown("## OO-LD playground", margin=(5, 15, 0, 15)),
            self.guide.view,
            pn.Row(left, self.splitter, right, sizing_mode="stretch_width", margin=0),
            sizing_mode="stretch_width",
        )

    def render(self, state: PlaygroundState, can_undo: bool) -> None:
        def broken(doc_id):
            return validation_result(state, doc_id).kind == validation.SYNTAX_ERROR

        self.schema_reference.disabled = broken("person_instance")
        self.link_both.disabled = (
            STEP_SECOND_NODE not in state.completed_steps or broken("person_schema") or broken("person_instance")
        )
        self.undo.disabled = not can_undo
        can_add = actions.can_add_examples(state)
        self.add_person.disabled = not can_add or actions.next_example_number(state, "person") is None
        self.add_organisation.disabled = (
            not can_add
            or not state.example_ids("person")
            or actions.next_example_number(state, "organisation") is None
        )
        self.graph.set_height(graph_height(state))
        self.guide.render(state)
        self._render_highlight(guide.guide_for(state))
        for badge, number, step in (
            (self._badge_schema_reference, 1, STEP_SCHEMA_REFERENCE),
            (self._badge_second_node, 4, STEP_SECOND_NODE),
            (self._badge_link_both, 5, STEP_LINK_BOTH),
            (self._badge_add_more, 6, STEP_ADD_MORE),
        ):
            html = badge_html(number, step in state.completed_steps)
            if badge.object != html:
                badge.object = html
        self.organisation_column.visible = any(i in state.visible_editors for i in data.DOC_IDS[2:])

    def _render_highlight(self, current: guide.Guide) -> None:
        """The controls of the next step get the highlight class, all others lose it."""
        controls = {
            "schema_reference": [self.schema_reference],
            "second_node": [self.second_node],
            "link_both": [self.link_both],
            "add_person": [self.add_person],
            "add_organisation": [self.add_organisation],
            "context": [self.snippet_cards["context"].card, self.snippet_cards["context"].button],
            "json_schema": [self.snippet_cards["json_schema"].card, self.snippet_cards["json_schema"].button],
        }
        for control_id, widgets in controls.items():
            classes = [NEXT_CLASS] if control_id in current.controls else []
            for widget in widgets:
                if list(widget.css_classes) != classes:
                    widget.css_classes = classes

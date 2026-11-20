"""Page layout of SPEC section 4 and the buttons that depend on the state."""

import panel as pn

from .. import data
from ..core import actions, validation
from ..core.state import STEP_SECOND_NODE, PlaygroundState
from .editor_card import EditorCard, editor_height, validation_result
from .graph_pane import GraphPane
from .snippet_card import SnippetCard
from .style import badge_html

LEFT_CSS = ":host { flex: 3 1 0; min-width: 480px; }"
RIGHT_CSS = ":host { flex: 2 1 0; min-width: 480px; }"


# Rough heights in pixels of the parts of the left column, to match the graph height to it
CARD_HEIGHT = 50  # a collapsed card with its margins
CARD_EXTRA = 100  # format switch and validation line of an expanded editor card
STEP_ROW_HEIGHT = 45
# Space of the right column besides the graph: buttons, summary, legend, forms
RIGHT_OVERHEAD = 400
MIN_GRAPH_HEIGHT, MAX_GRAPH_HEIGHT = 480, 760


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
    """Graph height that matches the height of the left column (estimated from the state)."""
    person = _column_height(state, data.DOC_IDS[:2]) + STEP_ROW_HEIGHT + 2 * CARD_HEIGHT
    organisation = _column_height(state, data.DOC_IDS[2:])
    left = STEP_ROW_HEIGHT + max(person, organisation)
    return max(MIN_GRAPH_HEIGHT, min(MAX_GRAPH_HEIGHT, left - RIGHT_OVERHEAD + 330))


def _numbered(number, widget) -> pn.Row:
    return pn.Row(pn.pane.HTML(badge_html(number), margin=(10, 5, 0, 5)), widget, margin=0)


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
            widget = pn.widgets.Button(name=label, **kwargs)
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
        top_row = pn.Row(
            _numbered(4, self.second_node),
            _numbered(4, self.link_both),
            pn.Spacer(sizing_mode="stretch_width"),
            self.undo,
            self.reset,
            sizing_mode="stretch_width",
            margin=(0, 0, 5, 0),
        )
        person_column = pn.Column(
            editor_cards["person_instance"].view,
            _numbered(1, self.schema_reference),
            editor_cards["person_schema"].view,
            snippet_cards["context"].view,
            snippet_cards["json_schema"].view,
            sizing_mode="stretch_width",
            margin=0,
        )
        self.organisation_column = pn.Column(
            editor_cards["organisation_instance"].view,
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
            pn.Row(self.add_person, self.add_organisation, margin=(0, 0, 5, 0)),
            graph.view,
            sizing_mode="stretch_width",
            stylesheets=[RIGHT_CSS],
            margin=(0, 10),
        )
        self.view = pn.Column(
            pn.pane.Markdown("## OO-LD playground", margin=(10, 15, 0, 15)),
            pn.Row(left, right, sizing_mode="stretch_width", margin=0),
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
        self.add_organisation.disabled = not can_add or actions.next_example_number(state, "organisation") is None
        self.graph.set_height(graph_height(state))
        self.organisation_column.visible = any(i in state.visible_editors for i in data.DOC_IDS[2:])

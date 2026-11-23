"""Guide: the next step and its texts follow the completed steps (also after Undo and Reset)."""

import itertools

import pytest

from oold_playground import data
from oold_playground.controller import Controller
from oold_playground.core import guide
from oold_playground.core.state import (
    STEP_CONTEXT,
    STEP_JSON_SCHEMA,
    STEP_LINK_BOTH,
    STEP_SCHEMA_REFERENCE,
    STEP_SECOND_NODE,
    initial_state,
)
from oold_playground.ui.guide_panel import guide_html

ORDER = (STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA, STEP_CONTEXT, STEP_SECOND_NODE, STEP_LINK_BOTH)
# next step -> (step number, title start)
EXPECTED = {
    STEP_SCHEMA_REFERENCE: (1, "Insert the schema reference"),
    STEP_JSON_SCHEMA: (2, "Add a JSON Schema"),
    STEP_CONTEXT: (3, "Add a JSON-LD context"),
    STEP_SECOND_NODE: (4, "Add a second node"),
    STEP_LINK_BOTH: (5, "Link both"),
}


def state_with(*steps):
    return initial_state().evolve(completed_steps=frozenset(steps))


def combinations():
    for size in range(len(ORDER) + 1):
        yield from itertools.combinations(ORDER, size)


@pytest.mark.parametrize("done", list(combinations()), ids=lambda d: "+".join(d) or "none")
def test_every_combination_maps_to_the_first_missing_step(done):
    current = guide.guide_for(state_with(*done))
    missing = [s for s in ORDER if s not in done]
    if not missing:
        assert current.key == guide.DONE and current.step is None
        assert not current.heading.startswith("Step")
        return
    number, title = EXPECTED[missing[0]]
    assert current.key == missing[0]
    assert current.heading == f"Step {number} of 5: {title}"
    assert current.click and current.observe


def test_heading_of_the_initial_state():
    assert guide.guide_for(initial_state()).heading == "Step 1 of 5: Insert the schema reference"


def test_step_3_explains_the_label_change():
    observe = guide.guide_for(state_with(STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA)).observe
    for text in ('"alice"', '"Alice"', "name", "schema:name"):
        assert text in observe


def test_after_step_5_the_guide_points_to_more_and_to_graph_edits():
    current = guide.guide_for(state_with(*ORDER))
    for text in ("Add more Persons", "Add more Organisations", "click a node", "right-click a link", "Add link"):
        assert text in current.click
    assert current.controls == ("add_person", "add_organisation")


def test_completed_step_numbers():
    assert guide.completed_step_numbers(initial_state()) == frozenset()
    assert guide.completed_step_numbers(state_with(STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA)) == {1, 2}
    assert guide.completed_step_numbers(state_with(STEP_SECOND_NODE)) == {4}
    assert guide.completed_step_numbers(state_with(*ORDER)) == {1, 2, 3, 4, 5}


def test_texts_use_no_em_or_en_dash():
    text = data.read_text("guide.yaml")
    assert "—" not in text and "–" not in text


def test_guide_html_shows_the_heading_and_escapes():
    html = guide_html(initial_state())
    assert "Step 1 of 5: Insert the schema reference" in html
    assert 'data-key="schema_reference"' in html and 'data-step="1"' in html
    assert "Copy &amp; insert" in guide_html(state_with(STEP_SCHEMA_REFERENCE))


def press(button):
    button.clicks += 1


def highlighted(app):
    page = app.page
    widgets = {
        "schema_reference": page.schema_reference,
        "context": app.snippet_cards["context"].card,
        "json_schema": app.snippet_cards["json_schema"].card,
        "second_node": page.second_node,
        "link_both": page.link_both,
        "add_person": page.add_person,
        "add_organisation": page.add_organisation,
    }
    return sorted(k for k, w in widgets.items() if "pl-next" in w.css_classes)


def test_controller_guide_highlight_and_check_marks_follow_steps_undo_and_reset():
    app = Controller()
    assert "Step 1 of 5" in app.page.guide.pane.object
    assert highlighted(app) == ["schema_reference"]
    assert "pl-check" not in app.page._badge_schema_reference.object
    press(app.page.schema_reference)
    assert "Step 2 of 5" in app.page.guide.pane.object
    assert highlighted(app) == ["json_schema"]
    assert "pl-check" in app.page._badge_schema_reference.object
    press(app.snippet_cards["json_schema"].button)
    assert "pl-check" in app.snippet_cards["json_schema"].header.object
    assert "Step 3 of 5" in app.page.guide.pane.object and highlighted(app) == ["context"]
    press(app.snippet_cards["context"].button)
    assert "Step 4 of 5: Add a second node" in app.page.guide.pane.object
    assert ">4</span>" in app.page._badge_second_node.object and ">5</span>" in app.page._badge_link_both.object
    press(app.page.second_node)
    assert "Step 5 of 5: Link both" in app.page.guide.pane.object and highlighted(app) == ["link_both"]
    assert "pl-check" in app.page._badge_second_node.object
    press(app.page.link_both)
    assert "All 5 steps are done" in app.page.guide.pane.object
    assert highlighted(app) == ["add_organisation", "add_person"]
    app.undo()
    assert "Step 5 of 5: Link both" in app.page.guide.pane.object and highlighted(app) == ["link_both"]
    assert "pl-check" not in app.page._badge_link_both.object
    app.reset()
    assert "Step 1 of 5" in app.page.guide.pane.object and highlighted(app) == ["schema_reference"]


def test_graph_height_stays_between_the_limits_and_grows_with_the_content():
    from oold_playground.core import actions
    from oold_playground.ui.layout import MAX_GRAPH_HEIGHT, MIN_GRAPH_HEIGHT, graph_height

    states = [initial_state()]
    for action in (
        actions.insert_schema_reference, actions.insert_context, actions.insert_json_schema,
        actions.add_second_node, actions.link_both,
    ):
        states.append(action(states[-1]))
    heights = [graph_height(s) for s in states]
    assert all(MIN_GRAPH_HEIGHT <= h <= MAX_GRAPH_HEIGHT for h in heights)
    assert heights[0] == MIN_GRAPH_HEIGHT and heights[-1] == MAX_GRAPH_HEIGHT
    assert heights == sorted(heights)

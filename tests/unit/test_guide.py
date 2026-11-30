"""Guide: the next step and its texts follow the completed steps (also after Undo and Reset)."""

import itertools

import pytest

from oold_playground import data
from oold_playground.controller import Controller
from oold_playground.core import guide
from oold_playground.core.state import (
    STEP_ADD_MORE,
    STEP_CONTEXT,
    STEP_JSON_SCHEMA,
    STEP_LINK_BOTH,
    STEP_SCHEMA_REFERENCE,
    STEP_SECOND_NODE,
    initial_state,
)
from oold_playground.ui.guide_panel import guide_html

ORDER = (STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA, STEP_CONTEXT, STEP_SECOND_NODE, STEP_LINK_BOTH, STEP_ADD_MORE)
# next step -> (step number, title start)
EXPECTED = {
    STEP_SCHEMA_REFERENCE: (1, "Insert the schema reference"),
    STEP_JSON_SCHEMA: (2, "Add a JSON Schema"),
    STEP_CONTEXT: (3, "Add a JSON-LD context"),
    STEP_SECOND_NODE: (4, "Add a second node"),
    STEP_LINK_BOTH: (5, "Link both"),
    STEP_ADD_MORE: (6, "Add more"),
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
    assert current.heading == f"Step {number} of 6: {title}"
    assert current.click and current.observe


def test_heading_of_the_initial_state():
    assert guide.guide_for(initial_state()).heading == "Step 1 of 6: Insert the schema reference"


def test_step_3_explains_the_label_change():
    observe = guide.guide_for(state_with(STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA)).observe
    for text in ('"alice"', '"Alice"', "name", "schema:name"):
        assert text in observe


TASKS = ("Add at least one more Person.", "Add one more Organisation.", "Add at least one more Person.")


def test_step_6_has_three_sub_tasks_and_the_employee_sentence():
    current = guide.guide_for(state_with(*ORDER[:-1]))
    assert current.key == STEP_ADD_MORE and current.step == 6
    assert current.title == "Add more"
    assert tuple(t for t, _ in current.tasks) == TASKS
    assert [d for _, d in current.tasks] == [False, False, False]
    assert current.observe == "A Person added to another Organisation than the first one uses another schema: Employee."
    assert current.controls == ("add_person",)


def test_step_6_highlight_and_checks_follow_the_sub_tasks():
    from oold_playground.core import actions

    s = walkthrough_states()[-1]
    s = actions.add_example(s, "person")
    current = guide.guide_for(s)
    assert [d for _, d in current.tasks] == [True, False, False] and current.controls == ("add_organisation",)
    s = actions.add_example(s, "organisation")
    current = guide.guide_for(s)
    assert [d for _, d in current.tasks] == [True, True, False] and current.controls == ("add_person",)
    html = guide_html(s)
    assert html.count('data-state="done"') == 2 and html.count('data-state="open"') == 1
    assert all(t in html for t in TASKS)
    s = actions.add_example(s, "person")
    assert guide.guide_for(s).key == guide.DONE


def test_after_step_6_the_guide_lists_what_to_explore():
    current = guide.guide_for(state_with(*ORDER))
    assert current.title == "All 6 steps are done, now explore" and current.controls == ()
    assert len(current.tasks) == 6 and all(d is None for _, d in current.tasks)
    assert "Person and Employee" in current.tasks[0][0]
    assert "Undo and Reset" in current.observe
    html = guide_html(state_with(*ORDER))
    assert "<li>" in html and "foaf:member" in html and "pl-task" not in html


def test_completed_step_numbers():
    assert guide.completed_step_numbers(initial_state()) == frozenset()
    assert guide.completed_step_numbers(state_with(STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA)) == {1, 2}
    assert guide.completed_step_numbers(state_with(STEP_SECOND_NODE)) == {4}
    assert guide.completed_step_numbers(state_with(*ORDER)) == {1, 2, 3, 4, 5, 6}


def test_texts_use_no_em_or_en_dash():
    text = data.read_text("guide.yaml")
    assert "—" not in text and "–" not in text


def test_guide_html_shows_the_heading_and_escapes():
    html = guide_html(initial_state())
    assert "Step 1 of 6: Insert the schema reference" in html
    assert 'data-key="schema_reference"' in html and 'data-step="1"' in html
    assert "Insert snippet to schema" in guide_html(state_with(STEP_SCHEMA_REFERENCE))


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
    assert "Step 1 of 6" in app.page.guide.pane.object
    assert highlighted(app) == ["schema_reference"]
    assert "pl-check" not in app.page._badge_schema_reference.object
    press(app.page.schema_reference)
    assert "Step 2 of 6" in app.page.guide.pane.object
    assert highlighted(app) == ["json_schema"]
    assert "pl-check" in app.page._badge_schema_reference.object
    press(app.snippet_cards["json_schema"].button)
    assert "pl-check" in app.snippet_cards["json_schema"].header.object
    assert "Step 3 of 6" in app.page.guide.pane.object and highlighted(app) == ["context"]
    press(app.snippet_cards["context"].button)
    assert "Step 4 of 6: Add a second node" in app.page.guide.pane.object
    assert ">4</span>" in app.page._badge_second_node.object and ">5</span>" in app.page._badge_link_both.object
    press(app.page.second_node)
    assert "Step 5 of 6: Link both" in app.page.guide.pane.object and highlighted(app) == ["link_both"]
    assert "pl-check" in app.page._badge_second_node.object
    press(app.page.link_both)
    assert "Step 6 of 6: Add more" in app.page.guide.pane.object
    assert highlighted(app) == ["add_person"]
    assert ">6</span>" in app.page._badge_add_more.object and "pl-check" not in app.page._badge_add_more.object
    assert highlighted(app) == ["add_person"] and app.page.add_organisation.disabled
    press(app.page.add_person)
    assert highlighted(app) == ["add_organisation"] and not app.page.add_organisation.disabled
    press(app.page.add_organisation)
    assert highlighted(app) == ["add_person"] and "pl-check" not in app.page._badge_add_more.object
    press(app.page.add_person)
    assert "All 6 steps are done" in app.page.guide.pane.object and highlighted(app) == []
    assert "pl-check" in app.page._badge_add_more.object
    press(app.page.add_person)
    assert "pl-check" in app.page._badge_add_more.object
    app.undo()
    assert "pl-check" in app.page._badge_add_more.object
    app.undo()
    assert "Step 6 of 6: Add more" in app.page.guide.pane.object
    assert "pl-check" not in app.page._badge_add_more.object
    app.undo()
    app.undo()
    assert "Step 6 of 6: Add more" in app.page.guide.pane.object
    assert "pl-check" not in app.page._badge_add_more.object
    app.undo()
    assert "Step 5 of 6: Link both" in app.page.guide.pane.object and highlighted(app) == ["link_both"]
    assert "pl-check" not in app.page._badge_link_both.object
    app.reset()
    assert "Step 1 of 6" in app.page.guide.pane.object and highlighted(app) == ["schema_reference"]


def walkthrough_states():
    from oold_playground.core import actions

    states = [initial_state()]
    for action in (
        actions.insert_schema_reference, actions.insert_context, actions.insert_json_schema,
        actions.add_second_node, actions.link_both,
    ):
        states.append(action(states[-1]))
    return states


def test_graph_height_stays_between_the_limits():
    from oold_playground.ui.layout import MAX_GRAPH_HEIGHT, MIN_GRAPH_HEIGHT, graph_height

    heights = [graph_height(s) for s in walkthrough_states()]
    assert all(MIN_GRAPH_HEIGHT <= h <= MAX_GRAPH_HEIGHT for h in heights)
    assert heights[0] == MIN_GRAPH_HEIGHT
    # all boxes expanded: the estimate reaches the maximum and does not exceed it
    full = walkthrough_states()[-1].evolve(
        expanded_editors=data.DOC_IDS, expanded_snippets=("context", "json_schema")
    )
    assert graph_height(full) == MAX_GRAPH_HEIGHT


def test_graph_height_follows_the_expanded_boxes():
    from oold_playground.ui.layout import MIN_GRAPH_HEIGHT, graph_height

    linked = walkthrough_states()[-1]
    collapsed = linked.evolve(expanded_editors=(), expanded_snippets=())
    one = collapsed.evolve(expanded_editors=("person_instance",))
    two = collapsed.evolve(expanded_editors=("person_instance", "person_schema"))
    assert graph_height(collapsed) == MIN_GRAPH_HEIGHT
    assert graph_height(one) <= graph_height(two) and graph_height(two) > MIN_GRAPH_HEIGHT
    # an expanded snippet card grows the column (the first one may stay below the minimum)
    heights = [graph_height(one.evolve(expanded_snippets=sn)) for sn in ((), ("context",), ("context", "json_schema"))]
    assert heights == sorted(heights) and heights[-1] > heights[0]
    assert graph_height(two.evolve(expanded_snippets=("context",))) > graph_height(two)
    # collapsing the boxes lowers the height again
    assert graph_height(two) > graph_height(one) and graph_height(one.evolve(expanded_editors=())) < graph_height(two)


def test_graph_height_includes_the_gaps():
    from oold_playground.ui import layout

    state = initial_state().evolve(expanded_editors=())
    base = layout.graph_height(state)
    # the Person column with the gap and the cards is taller than the minimum, not the empty column
    column = layout.STEP_ROW_HEIGHT + 2 * layout.CARD_HEIGHT + 2 * layout.CARD_HEIGHT + layout.SNIPPET_GAP
    assert layout.SNIPPET_GAP == 2 * layout.BUTTON_HEIGHT and layout.ORGANISATION_GAP == 51
    assert base == max(layout.MIN_GRAPH_HEIGHT, layout.STEP_ROW_HEIGHT + column - layout.RIGHT_OVERHEAD)


def test_browse_shows_other_cards_without_changing_the_state():
    from oold_playground.ui.guide_panel import GuidePanel

    panel = GuidePanel()
    state = state_with(STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA)
    panel.render(state)
    assert "Step 3 of 6" in panel.pane.object
    panel.browse(-1)
    assert "Step 2 of 6" in panel.pane.object
    assert guide.guide_for(state).key == STEP_CONTEXT
    # the badges and their orange next step still show the state
    assert panel.pane.object.count("#ff6a00") == 1
    panel.browse(1)
    panel.browse(1)
    assert "Step 4 of 6" in panel.pane.object


def test_browse_reaches_the_done_card_and_stops_at_the_ends():
    from oold_playground.ui.guide_panel import GuidePanel

    panel = GuidePanel()
    panel.render(initial_state())
    assert panel.previous.disabled and not panel.next.disabled
    panel.browse(-1)
    assert "Step 1 of 6" in panel.pane.object
    for _ in range(5):
        panel.browse(1)
    assert "Step 6 of 6" in panel.pane.object and not panel.next.disabled
    panel.browse(1)
    assert 'data-key="done"' in panel.pane.object and panel.next.disabled and not panel.previous.disabled
    panel.browse(1)
    assert 'data-key="done"' in panel.pane.object
    panel.next.clicks += 1
    panel.previous.clicks += 1
    assert "Step 6 of 6" in panel.pane.object


def test_browse_works_after_all_steps_are_done():
    from oold_playground.ui.guide_panel import GuidePanel

    panel = GuidePanel()
    panel.render(state_with(*ORDER))
    assert 'data-key="done"' in panel.pane.object and panel.next.disabled
    panel.browse(-1)
    assert "Step 6 of 6" in panel.pane.object and not panel.next.disabled


def test_browsed_step_6_card_shows_the_real_check_state():
    from oold_playground.ui.guide_panel import GuidePanel

    panel = GuidePanel()
    panel.render(state_with(*ORDER[:-1]))
    panel.browse(-1)
    panel.browse(1)
    assert 'data-state="open"' in panel.pane.object and 'data-state="done"' not in panel.pane.object
    panel.render(state_with(*ORDER))
    panel.browse(-1)
    assert "Step 6 of 6" in panel.pane.object


def test_a_new_state_shows_the_current_card_again():
    from oold_playground.ui.guide_panel import GuidePanel

    panel = GuidePanel()
    panel.render(initial_state())
    panel.browse(1)
    panel.browse(1)
    assert "Step 3 of 6" in panel.pane.object
    panel.render(initial_state())  # same state, browsing stays
    assert "Step 3 of 6" in panel.pane.object
    panel.render(state_with(STEP_SCHEMA_REFERENCE))
    assert "Step 2 of 6" in panel.pane.object and not panel.previous.disabled

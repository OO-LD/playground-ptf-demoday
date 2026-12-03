"""Guide: the next step and its texts follow the completed steps (also after Undo and Reset)."""

import itertools

import pytest

from oold_playground import data
from oold_playground.controller import Controller
from oold_playground.core import guide
from oold_playground.core.state import (
    STEP_ADD_MORE,
    STEP_AGE_FIXED,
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
    """State with the steps completed. Step 2 comes with the fixed age, as the guide needs both."""
    if STEP_JSON_SCHEMA in steps:
        steps += (STEP_AGE_FIXED,)
    return initial_state().evolve(completed_steps=frozenset(steps))


def fix_age(app):
    text = app.state.text("person_instance").replace("age: '32'", "age: 32")
    app.on_edit("person_instance", text, app.state.blocks("person_instance"))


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
    # step 2 needs the snippet and the fixed age
    snippet_only = initial_state().evolve(completed_steps=frozenset({STEP_JSON_SCHEMA}))
    age_only = initial_state().evolve(completed_steps=frozenset({STEP_AGE_FIXED}))
    assert guide.completed_step_numbers(snippet_only) == frozenset()
    assert guide.completed_step_numbers(age_only) == frozenset()
    assert guide.next_key(snippet_only.evolve(completed_steps=snippet_only.completed_steps | {STEP_SCHEMA_REFERENCE})) == STEP_JSON_SCHEMA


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
    assert "Step 0 (optional)" in app.page.guide.pane.object
    assert highlighted(app) == ["schema_reference"]
    assert "pl-check" not in app.page._badge_schema_reference.object
    press(app.page.schema_reference)
    assert "Step 2 of 6" in app.page.guide.pane.object
    assert highlighted(app) == ["json_schema"]
    assert "pl-check" in app.page._badge_schema_reference.object
    press(app.snippet_cards["json_schema"].button)
    assert "pl-check" in app.snippet_cards["json_schema"].header.object
    assert "Step 2 of 6" in app.page.guide.pane.object and highlighted(app) == ["json_schema"]
    fix_age(app)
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
    assert "Step 0 (optional)" in app.page.guide.pane.object and highlighted(app) == ["schema_reference"]


def walkthrough_states():
    from oold_playground.core import actions

    states = [initial_state()]
    for action in (
        actions.insert_schema_reference, actions.insert_context, actions.insert_json_schema,
        actions.add_second_node, actions.link_both,
    ):
        new = action(states[-1])
        if action is actions.insert_json_schema:  # the age exercise, as the controller does it
            text = new.text("person_instance").replace("age: '32'", "age: 32")
            new = actions.with_age_fixed(actions.edit_text(new, "person_instance", text, new.blocks("person_instance")))
        states.append(new)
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
    assert 'data-key="primer"' in panel.pane.object
    for _ in range(6):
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
    for _ in range(3):
        panel.browse(1)
    assert "Step 3 of 6" in panel.pane.object
    panel.render(initial_state())  # same state, browsing stays
    assert "Step 3 of 6" in panel.pane.object
    panel.render(state_with(STEP_SCHEMA_REFERENCE))
    assert "Step 2 of 6" in panel.pane.object and not panel.previous.disabled

def primer_html():
    return guide_html(initial_state(), guide.PRIMER)


def test_primer_card_has_five_closed_sections_with_use_cases_first():
    import re

    current = guide.guide_for(initial_state(), guide.PRIMER)
    assert current.heading == "Step 0 (optional): Before you start" and current.controls == ()
    assert [title for title, _ in current.sections][0] == "Use cases" and len(current.sections) == 5
    html = primer_html()
    assert html.count("<details>") == 5 and "<details open" not in html
    assert re.search(r"<details><summary>Use cases</summary><ul[^>]*><li>Industry:", html)
    assert 'data-key="primer"' in html and 'data-step="' in html
    assert "What you will see" not in html and "What to do" not in html
    assert html.count("<span") == 7  # badges for steps 0 to 6
    assert ">0</span>" in html and "#ff6a00" not in html  # step 0 gray, no orange badge on the primer
    step_1 = guide_html(initial_state(), STEP_SCHEMA_REFERENCE)
    assert step_1.count("#ff6a00") == 1 and ">0</span>" in step_1  # step 1 orange, step 0 still gray


def test_primer_renders_backtick_pairs_as_code_and_escapes_html():
    from oold_playground.ui.rich_text import rich_text

    assert rich_text("use `type` and `$ref`") == "use <code>type</code> and <code>$ref</code>"
    assert rich_text("a < b & `x<y`") == "a &lt; b &amp; <code>x&lt;y</code>"
    assert rich_text("one ` only") == "one ` only"
    assert rich_text("`a` and one ` left") == "<code>a</code> and one ` left"
    assert "<code>type</code>" in primer_html()


def test_other_cards_render_plain_texts_without_code():
    from oold_playground.ui import guide_panel

    assert "<code>" not in guide_html(initial_state())
    assert "<code>@reverse</code>" in guide_html(initial_state(), guide.DONE)
    assert guide.PRIMER not in guide.WALKTHROUGH and guide.next_key(initial_state()) == STEP_SCHEMA_REFERENCE
    assert guide.CARD_ORDER[0] == guide.PRIMER and guide.STEP_COUNT == 6
    assert guide_panel.guide_html is guide_html


def test_panel_starts_on_the_primer_and_browses_to_step_1_and_back():
    from oold_playground.ui.guide_panel import GuidePanel

    panel = GuidePanel()
    panel.render(initial_state())
    assert 'data-key="primer"' in panel.pane.object and panel.previous.disabled and not panel.next.disabled
    panel.browse(1)
    assert "Step 1 of 6" in panel.pane.object and not panel.previous.disabled
    panel.browse(-1)
    assert 'data-key="primer"' in panel.pane.object and panel.previous.disabled
    # the visitor left the primer once, so a new render of the initial state shows step 1
    panel.browse(1)
    panel.render(initial_state().evolve(graph_message="x"))
    assert "Step 1 of 6" in panel.pane.object


def test_completing_step_1_shows_step_2_without_browsing():
    from oold_playground.ui.guide_panel import GuidePanel

    panel = GuidePanel()
    panel.render(initial_state())
    assert 'data-key="primer"' in panel.pane.object
    panel.render(state_with(STEP_SCHEMA_REFERENCE))
    assert "Step 2 of 6" in panel.pane.object


def test_step_2_tasks_check_independently():
    snippet_only = initial_state().evolve(completed_steps=frozenset({STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA}))
    current = guide.guide_for(snippet_only)
    assert current.key == STEP_JSON_SCHEMA
    assert tuple(current.tasks) == (
        ("Insert the JSON Schema snippet.", True),
        ("Remove the quotes around the age value 32 in the Person instance.", False),
    )
    age_only = initial_state().evolve(completed_steps=frozenset({STEP_SCHEMA_REFERENCE, STEP_AGE_FIXED}))
    assert [d for _, d in guide.guide_for(age_only, STEP_JSON_SCHEMA).tasks] == [False, True]
    html = guide_html(snippet_only)
    assert html.count('data-state="done"') == 1 and html.count('data-state="open"') == 1


def test_step_2_is_complete_only_after_the_age_is_fixed_in_the_editor():
    app = Controller()
    press(app.page.schema_reference)
    press(app.snippet_cards["json_schema"].button)
    assert STEP_JSON_SCHEMA in app.state.completed_steps and STEP_AGE_FIXED not in app.state.completed_steps
    assert guide.next_key(app.state) == STEP_JSON_SCHEMA and 2 not in guide.completed_step_numbers(app.state)
    assert "Schema error" in app.editor_cards["person_instance"].validation_line.object
    fix_age(app)
    assert STEP_AGE_FIXED in app.state.completed_steps and 2 in guide.completed_step_numbers(app.state)
    assert guide.next_key(app.state) == STEP_CONTEXT
    # sticky: breaking the instance again keeps the marker
    app.on_edit("person_instance", "id: x\nage: '32'\n", ())
    assert STEP_AGE_FIXED in app.state.completed_steps and guide.next_key(app.state) == STEP_CONTEXT


def test_fixing_the_age_before_the_snippet_completes_step_2_on_insert():
    app = Controller()
    press(app.page.schema_reference)
    fix_age(app)
    assert STEP_AGE_FIXED not in app.state.completed_steps  # no schema with a number type yet
    press(app.snippet_cards["json_schema"].button)
    assert {STEP_JSON_SCHEMA, STEP_AGE_FIXED} <= app.state.completed_steps
    assert guide.next_key(app.state) == STEP_CONTEXT


def test_age_check_uses_the_schema_document_not_the_schema_key():
    app = Controller()  # step 1 is not done, the instance has no $schema
    press(app.snippet_cards["json_schema"].button)
    assert STEP_AGE_FIXED not in app.state.completed_steps
    fix_age(app)
    assert STEP_AGE_FIXED in app.state.completed_steps and STEP_SCHEMA_REFERENCE not in app.state.completed_steps


def test_undo_restores_the_state_without_the_age_marker():
    app = Controller()
    press(app.snippet_cards["json_schema"].button)
    fix_age(app)
    assert STEP_AGE_FIXED in app.state.completed_steps
    app.undo()
    assert STEP_AGE_FIXED not in app.state.completed_steps and STEP_JSON_SCHEMA in app.state.completed_steps


def test_rich_text_link_opens_in_new_tab():
    from oold_playground.ui.rich_text import rich_text

    assert rich_text("see [JSON](https://www.json.org/json-en.html) now") == (
        'see <a href="https://www.json.org/json-en.html" target="_blank" rel="noopener noreferrer">JSON</a> now'
    )
    assert rich_text("[a](http://x.org/p)") == '<a href="http://x.org/p" target="_blank" rel="noopener noreferrer">a</a>'


def test_rich_text_escapes_label_and_url_attribute():
    from oold_playground.ui.rich_text import rich_text

    out = rich_text('[<b>&](https://x.org/a"onmouseover="y)')
    assert "<b>" not in out and 'href="https://x.org/a&quot;onmouseover=&quot;y"' in out
    assert ">&lt;b&gt;&amp;</a>" in out and '"onmouseover="' not in out


def test_rich_text_keeps_other_links_and_unmatched_brackets_literal():
    from oold_playground.ui.rich_text import rich_text

    assert "<a" not in rich_text("[x](javascript:alert(1))") and "<a" not in rich_text("[x](ftp://a.org/f)")
    assert rich_text("[x](javascript:alert(1))") == "[x](javascript:alert(1))"
    assert rich_text("[open (https://x.org)") == "[open (https://x.org)"
    assert rich_text("[a](https://x.org") == "[a](https://x.org"


def test_rich_text_code_inside_a_link_label():
    from oold_playground.ui.rich_text import rich_text

    out = rich_text("[`@id`](https://www.w3.org/ns/json-ld.html#id)")
    assert out == (
        '<a href="https://www.w3.org/ns/json-ld.html#id" target="_blank" rel="noopener noreferrer"><code>@id</code></a>'
    )


def test_guide_card_links_open_in_new_tab():
    html = guide_html(initial_state(), STEP_SECOND_NODE)
    assert 'target="_blank" rel="noopener noreferrer">JSON</a> document' in html
    assert 'href="https://www.w3.org/ns/json-ld.html#id"' in html


def test_primer_triple_item_starts_with_semantic_triple_link():
    items = [item for _, items in guide.guide_for(initial_state(), guide.PRIMER).sections for item in items]
    triple = [item for item in items if "is one statement of subject" in item]
    assert len(triple) == 1
    html = primer_html()
    assert (
        '<li>A <a href="https://www.w3.org/TR/rdf11-primer/#section-triple" target="_blank" '
        'rel="noopener noreferrer">semantic triple</a> is one statement of subject, predicate (property) and object.'
    ) in html

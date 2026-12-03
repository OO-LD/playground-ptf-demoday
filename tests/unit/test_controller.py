"""Task 12: the controller connects the widgets to the core actions."""

import pytest

from oold_playground import data
from oold_playground.controller import Controller
from oold_playground.core.state import initial_state


@pytest.fixture
def app():
    return Controller()


def press(button):
    button.clicks += 1


def run_steps(app):
    press(app.page.schema_reference)
    press(app.snippet_cards["json_schema"].button)
    text = app.state.text("person_instance").replace("age: '32'", "age: 32")
    app.on_edit("person_instance", text, app.state.blocks("person_instance"))
    press(app.snippet_cards["context"].button)
    press(app.page.second_node)
    press(app.page.link_both)


def test_initial_render(app):
    assert app.state == initial_state()
    assert app.page.undo.disabled is True
    assert app.page.link_both.disabled is True
    assert app.page.add_person.disabled and app.page.add_organisation.disabled
    assert app.page.organisation_column.visible is False
    assert app.graph.summary.object == "Graph: 1 node, 0 edges"
    assert app.editor_cards["person_instance"].editor.value == initial_state().text("person_instance")


def test_steps_and_undo_back_to_initial(app):
    run_steps(app)
    assert app.graph.summary.object == "Graph: 4 nodes, 3 edges"
    assert app.page.organisation_column.visible is True
    assert app.page.link_both.disabled is False and not app.page.add_person.disabled
    for _ in range(6):
        press(app.page.undo)
    assert app.state == initial_state()
    assert app.page.undo.disabled is True
    assert app.editor_cards["person_schema"].editor.value == initial_state().text("person_schema")
    assert app.graph.summary.object == "Graph: 1 node, 0 edges"


def test_repeated_step_adds_no_history(app):
    press(app.page.schema_reference)
    length = len(app.history)
    press(app.page.schema_reference)
    assert len(app.history) == length == 1


def test_reset_restores_initial_state_and_clears_history(app):
    run_steps(app)
    press(app.page.reset)
    assert app.state == initial_state() and len(app.history) == 0
    assert app.page.undo.disabled is True


def test_typing_is_one_history_entry_and_render_echoes_nothing(app):
    editor = app.editor_cards["person_instance"].editor
    editor.param.update(value="id: https://example.org/person/x\nname: Bob\n", decorations=[])
    assert len(app.history) == 1
    assert app.state.text("person_instance").startswith("id: https://example.org/person/x")
    assert app.graph.summary.object.startswith("Graph: 1 node,")
    press(app.page.undo)
    assert editor.value == initial_state().text("person_instance")
    assert len(app.history) == 0


def test_format_switch_is_one_change(app):
    app.editor_cards["person_instance"].format_switch.value = "JSON"
    assert app.state.fmt("person_instance") == "json" and len(app.history) == 1
    assert app.editor_cards["person_instance"].editor.language == "json"


def test_syntax_error_disables_buttons(app):
    app.editor_cards["person_instance"].editor.value = "a: [1\n"
    assert app.page.schema_reference.disabled is True
    assert "Syntax error" in app.editor_cards["person_instance"].validation_line.object


def test_toggle_is_not_a_history_entry(app):
    app.editor_cards["person_schema"].card.collapsed = False
    assert "person_schema" in app.state.expanded_editors and len(app.history) == 0
    app.editor_cards["person_schema"].card.collapsed = True
    assert "person_schema" not in app.state.expanded_editors


def test_graph_delete_link_and_select_link_roundtrip(app):
    run_steps(app)
    before = len(app.history)
    app.graph.network.handle_network_event(
        "contextmenu",
        {"element_type": "edge", "element_id": "property:person_instance:works_for", "action_id": "delete"},
    )
    assert len(app.history) == before + 1
    assert "works_for" not in app.state.text("person_instance")
    assert app.graph.summary.object == "Graph: 4 nodes, 2 edges"
    app.graph.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    app.graph._links["works_for"][0].value = data.ACME_IRI
    app.graph._apply_clicked()
    assert "works_for" in app.state.text("person_instance")
    assert app.graph.summary.object == "Graph: 4 nodes, 3 edges"
    app.graph._links["works_for"][0].value = None
    app.graph._apply_clicked()
    assert "works_for" not in app.state.text("person_instance")


def test_schema_editor_edit_keeps_and_moves_the_left_blocks(app):
    run_steps(app)
    blocks = app.state.blocks("person_schema")
    assert blocks
    app.graph.network.handle_network_event("click", {"nodes": [data.PERSON_SCHEMA_IRI]})
    editor = app.schema_editor
    assert editor.doc_id == "person_schema" and editor.editor.decorations == []
    lines = app.state.text("person_schema").splitlines()
    start = min(b[0] for b in blocks)  # first line of the first block, 1-based
    lines.insert(start - 1, "description: Inserted")
    editor.editor.value = "\n".join(lines) + "\n"
    assert app.state.text("person_schema").splitlines()[start - 1] == "description: Inserted"
    moved = app.state.blocks("person_schema")
    assert [tuple(b) for b in moved] == [(s + 1, e + 1, c) for s, e, c in blocks]
    # the left box shows the same text with the moved blocks, the schema editor shows none
    left = app.editor_cards["person_schema"].editor
    assert left.value == editor.editor.value
    assert left.decorations == [{"start_line": s, "end_line": e, "color": c} for s, e, c in moved]
    assert editor.editor.decorations == []


def test_edit_in_the_left_box_shows_in_the_schema_editor(app):
    run_steps(app)
    app.graph.network.handle_network_event("click", {"nodes": [data.PERSON_SCHEMA_IRI]})
    app.editor_cards["person_schema"].editor.value = app.state.text("person_schema") + "# note\n"
    assert app.schema_editor.editor.value.endswith("# note\n")


def test_add_and_delete_example(app):
    run_steps(app)
    press(app.page.add_person)
    assert app.state.added_examples == ("person_example_1",)
    node = next(n for n in app.graph.network.nodes if n["kind"] == "example")
    app.graph.network.handle_network_event(
        "contextmenu", {"element_type": "node", "element_id": node["id"], "action_id": "delete"}
    )
    assert app.state.added_examples == ()


def test_rejected_edit_shows_message_without_history(app):
    run_steps(app)
    before = len(app.history)
    app.on_graph_edits([{"type": "set_value", "doc_id": "person_instance", "key": "name", "value": 5}])
    assert len(app.history) == before
    assert app.graph.message.object.startswith("⚠️")
    assert "name: Alice" in app.state.text("person_instance")


def test_apply_node_details_changes_document(app):
    run_steps(app)
    app.graph.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    app.graph._fields["schema:name"][0].value = "Alicia"
    app.graph._apply_clicked()
    assert "Alicia" in app.state.text("person_instance")
    assert "Alicia" in {n["label"] for n in app.graph.network.nodes}


def test_reset_shows_the_node_details_hint(app):
    run_steps(app)
    app.graph.network.handle_network_event("click", {"nodes": [data.ALICE_IRI], "edges": []})
    assert app.graph._fields
    press(app.page.reset)
    assert "Click a node" in app.graph.detail[0].object
    assert app.schema_editor.doc_id is None

"""Task 11: simulated event payloads of the graph become graph edits."""

import pytest

from oold_playground import data
from oold_playground.core import actions, documents, graph_model
from oold_playground.core.state import initial_state
from oold_playground.ui.editor_card import EditorCard
from oold_playground.ui.graph_pane import GraphPane


def linked_state():
    state = initial_state()
    for step in (
        actions.insert_schema_reference,
        actions.insert_context,
        actions.insert_json_schema,
        actions.add_second_node,
        actions.link_both,
    ):
        state = step(state)
        if step is actions.insert_json_schema:
            text = state.text("person_instance").replace("age: '32'", "age: 32")
            state = actions.edit_text(state, "person_instance", text, state.blocks("person_instance"))
    return state


@pytest.fixture
def pane():
    edits = []
    editor = EditorCard(
        None, lambda *a: None, lambda *a: None, lambda *a: None, standalone=True, title="Schema editor",
        header_color="#9aa0a6",
    )
    graph = GraphPane(edits.append, editor)
    graph.edits = edits
    return graph


def test_render_sets_nodes_edges_and_summary(pane):
    state = linked_state()
    pane.render(state)
    nodes, edges = graph_model.build(state)
    assert len(pane.network.nodes) == len(nodes) == 4
    assert [e["id"] for e in pane.network.edges] == [e["id"] for e in edges]
    assert pane.summary.object == f"Graph: {len(nodes)} nodes, {len(edges)} edges"
    assert pane.network.options["manipulation"] == {"enabled": False}
    assert pane.network.height == 600
    pane.set_height(700)
    assert pane.network.height == 700


def test_rendering_does_not_report_edits(pane):
    pane.render(linked_state())
    assert pane.edits == []


def test_click_on_instance_node_shows_editable_details(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI], "edges": []})
    assert set(pane._fields) == {"schema:name", "schema:email"}
    assert pane._fields["schema:name"][0].value == "Alice"
    assert pane.edits == []


def test_detail_labels_are_the_keys_without_property_titles(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI], "edges": []})
    assert [pane._fields[c][0].name for c in pane._fields] == ["name", "email"]


def titled_state(state, key, title):
    """Test-only state edit: a title on a property of the Person schema."""
    schema = documents.parse(state.text("person_schema"), state.fmt("person_schema"))
    schema["properties"][key]["title"] = title
    return state.with_document("person_schema", documents.dump(schema, state.fmt("person_schema")), ())


def test_detail_label_is_the_property_title(pane):
    state = titled_state(linked_state(), "name", "Full name")
    pane.render(state)
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI], "edges": []})
    assert [pane._fields[c][0].name for c in pane._fields] == ["Full name", "email"]


def test_property_label_falls_back_to_the_key():
    from oold_playground.ui.graph_pane import property_label

    state = linked_state()
    person = {"$schema": data.PERSON_SCHEMA_IRI}
    assert property_label(state, person, "name") == "name"
    assert property_label(state, {}, "name") == "name"  # no $schema
    assert property_label(state, {"$schema": "https://example.org/nope"}, "name") == "name"
    assert property_label(state, {"$schema": 5}, "name") == "name"
    assert property_label(state, person, "unknown") == "unknown"
    broken = state.with_document("person_schema", "a: [1\n", ())
    assert property_label(broken, person, "name") == "name"
    no_properties = state.with_document("person_schema", "title: Person\n", ())
    assert property_label(no_properties, person, "name") == "name"
    assert property_label(titled_state(state, "name", "Full name"), person, "name") == "Full name"


def test_click_on_schema_node_points_to_the_schema_editor(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.PERSON_SCHEMA_IRI]})
    assert pane._fields == {} and pane._links == {}
    assert pane.detail[0].object == "**Person** (schema)"
    assert pane.detail[1].object == "Schema nodes can be edited in the schema editor on the right."
    assert pane.schema_editor.doc_id == "person_schema"
    assert pane.schema_editor.editor.value == linked_state().text("person_schema")


def test_schema_editor_is_unbound_for_instance_nodes_and_no_selection(pane):
    pane.render(linked_state())
    assert pane.schema_editor.doc_id is None
    assert pane.schema_editor.message.object == "Select a node in the graph."
    pane.network.handle_network_event("click", {"nodes": [data.PERSON_SCHEMA_IRI]})
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    assert pane.schema_editor.doc_id is None and pane.schema_editor.body.visible is False
    assert pane.schema_editor.message.object == "Instance nodes can only be edited through the form editor to the left."
    pane.network.handle_network_event("click", {"nodes": []})
    assert pane.schema_editor.message.object == "Select a node in the graph."


def test_click_on_background_clears_details(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    pane.network.handle_network_event("click", {"nodes": [], "edges": []})
    assert pane._fields == {}


def test_apply_name_and_value_gives_rename_and_set_value(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    pane._fields["schema:name"][0].value = "Alicia"
    pane._fields["schema:email"][0].value = "a@example.org"
    pane._apply_clicked()
    assert pane.edits == [[
        {"type": "rename", "doc_id": "person_instance", "name": "Alicia"},
        {"type": "set_value", "doc_id": "person_instance", "key": "email", "value": "a@example.org"},
    ]]


def test_apply_without_change_reports_nothing(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    pane._apply_clicked()
    assert pane.edits == []


def test_context_menu_delete_edge_gives_delete_link(pane):
    pane.render(linked_state())
    pane.network.handle_network_event(
        "contextmenu",
        {"element_type": "edge", "element_id": "property:person_instance:works_for", "action_id": "delete"},
    )
    assert pane.edits == [[{"type": "delete_link", "source_doc_id": "person_instance", "property_key": "works_for"}]]


def test_context_menu_delete_example_node_gives_delete_example(pane):
    state = actions.add_example(linked_state(), "person")
    pane.render(state)
    node = next(n for n in graph_model.build(state)[0] if n["kind"] == "example")
    pane.network.handle_network_event(
        "contextmenu", {"element_type": "node", "element_id": node["id"], "action_id": "delete"}
    )
    assert pane.edits == [[{"type": "delete_example", "doc_id": "person_example_1"}]]


def test_context_menu_on_instance_node_gives_nothing(pane):
    pane.render(linked_state())
    pane.network.handle_network_event(
        "contextmenu", {"element_type": "node", "element_id": data.ALICE_IRI, "action_id": "delete"}
    )
    assert pane.edits == []


def test_menu_entries_come_from_callback_name_dict(pane):
    state = actions.add_example(linked_state(), "person")
    pane.render(state)
    by_id = {n["id"]: n for n in pane.network.nodes}
    assert [n["callback_name_dict"] for n in by_id.values() if n["kind"] == "example"] == [{"delete": "Delete"}]
    assert all("callback_name_dict" not in n for n in by_id.values() if n["kind"] != "example")
    assert {e["callback_name_dict"]["delete"] for e in pane.network.edges if e["kind"] == "property"} == {"Delete link"}


def without_link(state):
    state, error = graph_model.apply_graph_edit(
        state, {"type": "delete_link", "source_doc_id": "person_instance", "property_key": "works_for"}
    )
    assert error is None
    return state


def test_link_select_lists_the_other_entities_and_preselects_the_value(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    select, original = pane._links["works_for"]
    assert select.name == "works_for"
    assert list(select.options) == ["(none)", "ACME Inc."]
    assert select.value == original == data.ACME_IRI


def test_link_select_changes_the_value_with_set_value(pane):
    state = without_link(linked_state())
    pane.render(state)
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    select, original = pane._links["works_for"]
    assert select.value is None and original is None
    pane._apply_clicked()
    assert pane.edits == []
    select.value = data.ACME_IRI
    pane._fields["schema:name"][0].value = "Alicia"
    pane._apply_clicked()
    assert pane.edits == [[
        {"type": "set_value", "doc_id": "person_instance", "key": "works_for", "value": data.ACME_IRI},
        {"type": "rename", "doc_id": "person_instance", "name": "Alicia"},
    ]]


def test_link_select_none_gives_delete_link(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    pane._links["works_for"][0].value = None
    pane._apply_clicked()
    assert pane.edits == [[{"type": "delete_link", "source_doc_id": "person_instance", "property_key": "works_for"}]]


def test_no_link_select_without_link_term_in_the_schema_context(pane):
    pane.render(initial_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI]})
    assert pane._links == {}


def test_add_link_form_is_gone_and_the_schema_editor_takes_its_place(pane):
    assert not hasattr(pane, "add_button")
    assert pane.forms[0].title == "Node details"
    assert pane.forms[1] is pane.schema_editor.view and pane.schema_editor.card.title == "Schema editor"


def test_rejected_edit_message_is_shown(pane):
    state = linked_state()
    state, error = graph_model.apply_graph_edit(
        state, {"type": "set_value", "doc_id": "person_instance", "key": "email", "value": "not an email"}
    )
    state, error = graph_model.apply_graph_edit(
        state, {"type": "set_value", "doc_id": "person_instance", "key": "name", "value": 5}
    )
    assert error
    pane.render(state)
    assert pane.message.object.startswith("⚠️")


def test_detail_shows_hint_on_first_render(pane):
    pane.clear_selection()
    pane.render(initial_state())
    assert "Click a node" in pane.detail[0].object


def test_detail_shows_hint_again_after_selected_node_is_cleared(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI], "edges": []})
    assert pane._fields
    pane.clear_selection()
    pane.render(initial_state())
    assert "Click a node" in pane.detail[0].object


def test_graph_data_element_lists_nodes_and_edges(pane):
    import html
    import json

    state = linked_state()
    pane.render(state)
    raw = pane.graph_data.object
    assert 'id="pl-graph-data"' in raw and 'style="display:none"' in raw
    payload = json.loads(html.unescape(raw.split('data-graph="', 1)[1].split('"', 1)[0]))
    nodes, edges = graph_model.build(state)
    assert [n["id"] for n in payload["nodes"]] == [n["id"] for n in nodes]
    assert set(payload["nodes"][0]) == {"id", "label", "kind", "color"}
    assert set(payload["edges"][0]) == {"from", "to", "label", "kind"}
    assert {"from": data.ALICE_IRI, "to": data.ACME_IRI, "label": "schema:worksFor", "kind": "property"} in payload["edges"]


def test_summary_text_singular_and_plural():
    from oold_playground.ui.graph_pane import summary_text

    assert summary_text(1, 0) == "Graph: 1 node, 0 edges"
    assert summary_text(2, 1) == "Graph: 2 nodes, 1 edge"
    assert summary_text(4, 3) == "Graph: 4 nodes, 3 edges"


def test_legend_lists_only_kinds_in_the_graph(pane):
    pane.render(initial_state())
    html = pane.legend.object
    assert "Person instance" in html
    for text in ("Person schema", "Organisation", "Employee schema", "HasSchema", "Property link"):
        assert text not in html
    state = initial_state()
    for step in (
        actions.insert_schema_reference,
        actions.insert_context,
        actions.insert_json_schema,
    ):
        state = step(state)
    pane.render(state)
    html = pane.legend.object
    assert "Person schema" in html and "HasSchema" in html
    assert "Organisation" not in html and "Property link" not in html
    pane.render(linked_state())
    html = pane.legend.object
    for text in ("Person instance", "Person schema", "Organisation instance", "Organisation schema",
                 "HasSchema", "Property link"):
        assert text in html
    assert "Employee schema" not in html
    assert data.DOC_COLORS["organisation_schema"] in html


def test_legend_shows_employee_schema_only_with_an_employee(pane):
    from oold_playground.ui.graph_pane import legend_html

    nodes = [{"id": "e", "doc_id": "employee_schema", "kind": "schema"}]
    assert "Employee schema" in legend_html(nodes, [])
    assert "Employee schema" not in legend_html([], [])


def test_network_javascript_fits_the_view_after_changes():
    assert pane_esm_patched()


def pane_esm_patched() -> bool:
    from oold_playground.ui.graph_pane import FitVisNetwork

    return FitVisNetwork._esm.count("r.network.fit({maxZoomLevel") == 2


def test_graph_has_no_physics_and_a_fixed_layout():
    from oold_playground.ui.graph_pane import OPTIONS, layout_positions

    assert OPTIONS["physics"] == {"enabled": False}
    nodes = [
        {"id": "p", "doc_id": "person_instance", "kind": "instance"},
        {"id": "e1", "doc_id": "person_example_1", "kind": "example"},
        {"id": "o", "doc_id": "organisation_instance", "kind": "instance"},
        {"id": "ps", "doc_id": "person_schema", "kind": "schema"},
        {"id": "os", "doc_id": "organisation_schema", "kind": "schema"},
    ]
    positions = layout_positions(nodes)
    assert positions == layout_positions(list(reversed(nodes)))
    assert len(set(positions.values())) == len(nodes)
    assert positions["ps"][1] == positions["os"][1] < positions["p"][1]
    assert positions["e1"][0] < positions["p"][0] < positions["o"][0]
    assert OPTIONS["edges"]["smooth"]["type"] == "curvedCW"


def test_employee_and_example_organisation_rows_above_the_schemas():
    from oold_playground.ui.graph_pane import ROW_HEIGHT, layout_positions

    state = actions.add_example(actions.add_example(actions.add_example(linked_state(), "person"), "organisation"), "person")
    nodes = graph_model.build(state)[0]
    pos = layout_positions(nodes)
    person, employee_schema = pos[data.PERSON_SCHEMA_IRI], pos[data.EMPLOYEE_SCHEMA_IRI]
    assert employee_schema == (person[0], person[1] - ROW_HEIGHT)
    employee = next(n["id"] for n in nodes if n.get("schema") == data.EMPLOYEE_SCHEMA_IRI)
    assert pos[employee] == (employee_schema[0], employee_schema[1] - ROW_HEIGHT)
    acme, org_schema = pos[data.ACME_IRI], pos[data.ORGANISATION_SCHEMA_IRI]
    example = next(n["id"] for n in nodes if n["kind"] == "example" and n["doc_id"].startswith("organisation"))
    assert acme[0] == org_schema[0] == pos[example][0]
    assert pos[example][1] - org_schema[1] == org_schema[1] - acme[1] == -ROW_HEIGHT
    assert len(set(pos.values())) == len(nodes)


def test_dropped_node_keeps_its_position_until_reset(pane):
    state = linked_state()
    pane.render(state)
    node_id = data.ACME_IRI
    x, y = pane._positions[node_id]
    pane.on_network_event("dragStart", {"nodes": [node_id], "pointer": {"canvas": {"x": 10, "y": 20}}})
    pane.on_network_event("dragEnd", {"nodes": [node_id], "pointer": {"canvas": {"x": 110, "y": -30}}})
    pane.render(actions.add_example(state, "person"))
    moved = next(n for n in pane.network.nodes if n["id"] == node_id)
    assert (moved["x"], moved["y"]) == (x + 100, y - 50)
    pane.clear_selection()
    pane.render(state)
    reset = next(n for n in pane.network.nodes if n["id"] == node_id)
    assert (reset["x"], reset["y"]) == (x, y)


def test_employee_has_an_employed_at_select(pane):
    state = actions.add_example(actions.add_example(actions.add_example(linked_state(), "person"), "organisation"), "person")
    state = actions.add_example(state, "person")  # person_example_3 has an email
    pane.render(state)
    node = next(n for n in graph_model.build(state)[0] if n["doc_id"] == "person_example_3")
    pane.network.handle_network_event("click", {"nodes": [node["id"]]})
    select, original = pane._links["employed_at"]
    assert select.name == "employed_at" and original == select.value
    assert "email" not in pane._links and "email" in [pane._fields[c][0].name for c in pane._fields]


def test_employee_without_email_has_no_email_select(pane):
    state = actions.add_example(actions.add_example(actions.add_example(linked_state(), "person"), "organisation"), "person")
    state = actions.add_example(state, "person")
    doc_id = "person_example_2"
    assert "email" not in documents.parse(state.text(doc_id), state.fmt(doc_id))
    pane.render(state)
    node = next(n for n in graph_model.build(state)[0] if n["doc_id"] == doc_id)
    pane.network.handle_network_event("click", {"nodes": [node["id"]]})
    assert "email" not in pane._links
    assert "employed_at" in pane._links


def test_organisation_without_url_has_no_url_select(pane):
    # ACME has no url; the url term is '@type': '@id' but its property has format: uri
    state = linked_state()
    assert "url" not in documents.parse(state.text("organisation_instance"), state.fmt("organisation_instance"))
    pane.render(state)
    node = next(n for n in graph_model.build(state)[0] if n["doc_id"] == "organisation_instance")
    pane.network.handle_network_event("click", {"nodes": [node["id"]]})
    assert "url" not in pane._links


def range_state():
    """Linked state with an example Person and an example Organisation (the example Person is an Employee)."""
    return actions.add_example(actions.add_example(actions.add_example(linked_state(), "person"), "organisation"), "person")


def click_node(pane, doc_id):
    node = next(n for n in pane._nodes if n["doc_id"] == doc_id)
    pane.network.handle_network_event("click", {"nodes": [node["id"]]})
    return node


def test_works_for_select_offers_only_organisations(pane):
    pane.render(range_state())
    click_node(pane, "person_instance")
    organisations = [n["label"] for n in pane._nodes if n["doc_id"].startswith("organisation") and n["kind"] != "schema"]
    options = list(pane._links["works_for"][0].options)
    assert options == ["(none)", *organisations] and len(options) == 3
    assert not any(n["label"] in options for n in pane._nodes if n["doc_id"].startswith("person"))


def test_employed_at_select_offers_only_organisations(pane):
    pane.render(range_state())
    click_node(pane, "person_example_2")
    options = pane._links["employed_at"][0].options
    organisation_ids = {n["id"] for n in pane._nodes if n["doc_id"].startswith("organisation") and n["kind"] != "schema"}
    assert list(options.values())[0] is None and set(list(options.values())[1:]) == organisation_ids


def test_value_outside_the_range_stays_selectable_and_selected(pane):
    state = range_state()
    example = next(n for n in graph_model.build(state)[0] if n["doc_id"] == "person_example_1")
    state, error = graph_model.apply_graph_edit(
        state, {"type": "set_value", "doc_id": "person_instance", "key": "works_for", "value": example["id"]}
    )
    assert error is None
    pane.render(state)
    click_node(pane, "person_instance")
    select = pane._links["works_for"][0]
    assert example["id"] in select.options.values() and select.value == example["id"]

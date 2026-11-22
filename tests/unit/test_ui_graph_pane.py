"""Task 11: simulated event payloads of the graph become graph edits."""

import pytest

from oold_playground import data
from oold_playground.core import actions, graph_model
from oold_playground.core.state import initial_state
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
    return state


@pytest.fixture
def pane():
    edits = []
    graph = GraphPane(edits.append)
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


def test_detail_labels_show_key_and_compact_iri(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.ALICE_IRI], "edges": []})
    assert [pane._fields[c][0].name for c in pane._fields] == ["name (schema:name)", "email (schema:email)"]


def test_click_on_schema_node_is_read_only(pane):
    pane.render(linked_state())
    pane.network.handle_network_event("click", {"nodes": [data.PERSON_SCHEMA_IRI]})
    assert pane._fields == {}
    assert "read-only" in pane.detail[0].object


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


def test_add_link_form_gives_add_link(pane):
    state = linked_state()
    state, error = graph_model.apply_graph_edit(
        state, {"type": "delete_link", "source_doc_id": "person_instance", "property_key": "works_for"}
    )
    assert error is None
    pane.render(state)
    assert pane.property_select.options == ["works_for"]
    assert pane.add_button.disabled is False
    pane.source_select.value = "Alice"
    pane.target_select.value = "ACME Inc."
    pane.add_button.clicks += 1
    assert pane.edits == [[
        {"type": "add_link", "source_doc_id": "person_instance", "property_key": "works_for", "target_iri": data.ACME_IRI}
    ]]


def test_add_link_disabled_without_link_property(pane):
    pane.render(initial_state())
    assert pane.property_select.options == []
    assert pane.add_button.disabled is True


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


def test_legend_lists_documents_and_edge_types(pane):
    html = pane.legend.object
    for text in ("Person instance", "Person schema", "Organisation instance", "Organisation schema",
                 "HasSchema", "Property link"):
        assert text in html
    for color in data.DOC_COLORS.values():
        assert color in html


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

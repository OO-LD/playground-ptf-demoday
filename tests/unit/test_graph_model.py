import pytest

from oold_playground import data
from oold_playground.core import documents as d
from oold_playground.core import graph_model as gm
from oold_playground.core import snippets as sn
from oold_playground.core.state import initial_state


def snippet_step(state, doc_id, snippet_id):
    text, blocks = sn.apply(state.text(doc_id), state.fmt(doc_id), sn.get(snippet_id), state.blocks(doc_id))
    return state.with_document(doc_id, text, blocks)


def add_example(state, kind, number):
    doc_id = f"{kind}_example_{number}"
    text = d.dump(data.example_documents(kind)[number - 1], "yaml")
    return state.evolve(
        documents=state.documents.set(doc_id, text),
        formats=state.formats.set(doc_id, "yaml"),
        decorations=state.decorations.set(doc_id, ()),
        added_examples=state.added_examples + (doc_id,),
    )


def steps_1_to_4():
    s = initial_state()
    s = snippet_step(s, "person_instance", "schema_reference")
    s = snippet_step(s, "person_schema", "context")
    s = snippet_step(s, "person_schema", "json_schema")
    s = s.with_document("person_instance", s.text("person_instance").replace("age: '32'", "age: 32"))
    s = s.evolve(visible_editors=s.visible_editors + ("organisation_instance", "organisation_schema"))
    for doc_id, sid in (
        ("person_schema", "link_context"),
        ("person_schema", "link_schema"),
        ("person_instance", "link_instance"),
    ):
        s = snippet_step(s, doc_id, sid)
    return s


def test_initial_state_one_node_no_edges():
    nodes, edges = gm.build(initial_state())
    assert len(nodes) == 1 and edges == []
    assert nodes[0]["kind"] == "instance" and nodes[0]["label"] == "alice"


def test_step_1_adds_schema_node_and_has_schema_edge():
    s = snippet_step(initial_state(), "person_instance", "schema_reference")
    nodes, edges = gm.build(s)
    assert [n["kind"] for n in nodes] == ["instance", "schema"]
    assert [e["label"] for e in edges] == ["HasSchema"]
    assert nodes[1]["id"] == data.PERSON_SCHEMA_IRI and nodes[1]["color"] == "#1f5fd6"
    assert "callback_name_dict" not in nodes[1] and "callback_name_dict" not in edges[0]


def test_step_2_label_and_details():
    s = snippet_step(initial_state(), "person_instance", "schema_reference")
    s = snippet_step(s, "person_schema", "context")
    nodes, _ = gm.build(s)
    assert nodes[0]["label"] == "Alice"
    assert nodes[0]["details"] == {"schema:name": "Alice", "schema:email": "alice@example.org"}


def test_steps_1_to_4():
    nodes, edges = gm.build(steps_1_to_4())
    assert len(nodes) == 4
    assert sorted(e["label"] for e in edges) == ["HasSchema", "HasSchema", "schema:worksFor"]
    link = next(e for e in edges if e["kind"] == "property")
    assert (link["from"], link["to"]) == (data.ALICE_IRI, data.ACME_IRI)
    assert link["property"] == "works_for" and link["callback_name_dict"] == {"delete": "Delete link"}
    colors = {n["kind"] + n["doc_id"]: n["color"] for n in nodes}
    assert colors["instanceperson_instance"] == "#e6c300"
    assert colors["instanceorganisation_instance"] == "#7a5c8c"
    assert colors["schemaorganisation_schema"] == "#f07800"


def test_person_examples_link_to_acme():
    s = add_example(add_example(steps_1_to_4(), "person", 1), "person", 2)
    nodes, edges = gm.build(s)
    examples = [n for n in nodes if n["kind"] == "example"]
    assert len(examples) == 2 and all(n["callback_name_dict"] == {"delete": "Delete"} for n in examples)
    for n in examples:
        edge = next(e for e in edges if e["from"] == n["id"] and e["kind"] == "property")
        assert edge["label"] == "schema:worksFor" and edge["to"] == data.ACME_IRI


def test_organisation_example_has_no_work_edge():
    s = add_example(steps_1_to_4(), "organisation", 1)
    nodes, edges = gm.build(s)
    node = next(n for n in nodes if n["kind"] == "example")
    assert node["color"] == "#7a5c8c" and node["label"] == "Globex Corp."
    assert [e["kind"] for e in edges if e["from"] == node["id"]] == ["has_schema"]


def test_unmapped_property_produces_no_edge():
    s = snippet_step(initial_state(), "person_instance", "schema_reference")
    s = snippet_step(s, "person_schema", "context")
    s = s.with_document("person_instance", s.text("person_instance") + "knows: https://example.org/org/acme\n")
    s = s.evolve(visible_editors=s.visible_editors + ("organisation_instance",))
    nodes, edges = gm.build(s)
    assert len(nodes) == 4
    assert all(e["kind"] != "property" for e in edges)


def test_unparsable_document_is_skipped():
    s = steps_1_to_4().with_document("person_instance", "a: [")
    nodes, edges = gm.build(s)
    assert all(n["doc_id"] != "person_instance" for n in nodes)
    assert all(e["from"] != data.ALICE_IRI for e in edges)


def test_rename_changes_name():
    s, err = gm.apply_graph_edit(steps_1_to_4(), {"type": "rename", "doc_id": "person_instance", "name": "Alicia"})
    assert err is None and d.parse(s.text("person_instance"), "yaml")["name"] == "Alicia"
    assert gm.build(s)[0][0]["label"] == "Alicia"


def test_set_value_changes_property():
    s, err = gm.apply_graph_edit(
        steps_1_to_4(), {"type": "set_value", "doc_id": "person_instance", "key": "email", "value": "a@b.org"}
    )
    assert err is None and d.parse(s.text("person_instance"), "yaml")["email"] == "a@b.org"


def test_set_value_keeps_color_blocks_aligned():
    s, _ = gm.apply_graph_edit(
        steps_1_to_4(), {"type": "set_value", "doc_id": "person_instance", "key": "email", "value": "x@y.z"}
    )
    lines = s.text("person_instance").splitlines()
    assert [lines[b[0] - 1] for b in s.blocks("person_instance")] == [
        "$schema: https://example.org/schema/Person",
        "works_for: https://example.org/org/acme",
    ]


def test_delete_and_set_link():
    s, err = gm.apply_graph_edit(
        steps_1_to_4(), {"type": "delete_link", "source_doc_id": "person_instance", "property_key": "works_for"}
    )
    assert err is None and "works_for" not in d.parse(s.text("person_instance"), "yaml")
    assert all(e["kind"] != "property" for e in gm.build(s)[1])
    s, err = gm.apply_graph_edit(
        s,
        {"type": "set_value", "doc_id": "person_instance", "key": "works_for", "value": data.ACME_IRI},
    )
    assert err is None and d.parse(s.text("person_instance"), "yaml")["works_for"] == data.ACME_IRI
    assert any(e["label"] == "schema:worksFor" for e in gm.build(s)[1])


def test_delete_example_removes_document():
    s = add_example(steps_1_to_4(), "person", 1)
    s, err = gm.apply_graph_edit(s, {"type": "delete_example", "doc_id": "person_example_1"})
    assert err is None and "person_example_1" not in s.documents and s.added_examples == ()
    assert len(gm.build(s)[0]) == 4


def test_delete_example_rejects_editor_document():
    _, err = gm.apply_graph_edit(steps_1_to_4(), {"type": "delete_example", "doc_id": "person_instance"})
    assert err


@pytest.mark.parametrize(
    "edit",
    [
        {"type": "set_value", "doc_id": "person_schema", "key": "title", "value": "X"},
        {"type": "rename", "doc_id": "organisation_schema", "name": "X"},
        {"type": "delete_link", "source_doc_id": "person_schema", "property_key": "works_for"},
    ],
)
def test_schema_edit_rejected(edit):
    s = steps_1_to_4()
    new, err = gm.apply_graph_edit(s, edit)
    assert err and "Schema" in err and new.documents == s.documents


def test_invalid_edit_rejected_with_reason():
    s = steps_1_to_4()
    new, err = gm.apply_graph_edit(s, {"type": "set_value", "doc_id": "person_instance", "key": "name", "value": 42})
    assert err.startswith("❌ Schema error, line ") and "(name)" in err
    assert new.documents == s.documents and new.graph_message == err


def test_rename_without_name_mapping_rejected():
    _, err = gm.apply_graph_edit(initial_state(), {"type": "rename", "doc_id": "person_instance", "name": "X"})
    assert err and "schema:name" in err


def test_accepted_edit_clears_message():
    s = steps_1_to_4().evolve(graph_message="old")
    s, err = gm.apply_graph_edit(s, {"type": "rename", "doc_id": "person_instance", "name": "B"})
    assert err is None and s.graph_message is None


def vocab_state():
    """Context with `@vocab` only: the key lookup of the context terms does not know `nickname`."""
    s = snippet_step(initial_state(), "person_instance", "schema_reference")
    schema = {"@context": {"@vocab": "https://schema.org/", "id": "@id"}, "title": "Person"}
    s = s.with_document("person_schema", d.dump(schema, "yaml"))
    text = s.text("person_instance") + "name: Alice\nnickname: Al\n"
    return s.with_document("person_instance", text)


def test_details_and_label_come_from_expansion_with_vocab():
    nodes, _ = gm.build(vocab_state())
    node = nodes[0]
    assert node["label"] == "Alice"
    assert node["details"]["https://schema.org/nickname"] == "Al"
    assert node["details"]["https://schema.org/name"] == "Alice"
    assert node["detail_keys"]["https://schema.org/nickname"] == "nickname"


def test_property_edge_comes_from_expansion_with_vocab():
    s = vocab_state()
    schema = {
        "@context": {
            "@vocab": "https://schema.org/",
            "id": "@id",
            "worksFor": {"@type": "@id"},
        }
    }
    s = s.with_document("person_schema", d.dump(schema, "yaml"))
    s = s.with_document("person_instance", s.text("person_instance") + "worksFor: https://example.org/org/acme\n")
    s = s.evolve(visible_editors=s.visible_editors + ("organisation_instance",))
    _, edges = gm.build(s)
    link = next(e for e in edges if e["kind"] == "property")
    assert link["label"] == "https://schema.org/worksFor" and link["property"] == "worksFor"
    assert link["to"] == data.ACME_IRI


def test_set_value_edit_with_vocab_uses_original_key():
    s, err = gm.apply_graph_edit(
        vocab_state(), {"type": "set_value", "doc_id": "person_instance", "key": "nickname", "value": "Lia"}
    )
    assert err is None and d.parse(s.text("person_instance"), "yaml")["nickname"] == "Lia"
    s, err = gm.apply_graph_edit(s, {"type": "rename", "doc_id": "person_instance", "name": "Bob"})
    assert err is None and gm.build(s)[0][0]["label"] == "Bob"


def employee_state():
    s = initial_state()
    s = s.evolve(visible_editors=("person_instance", "person_schema", "organisation_instance", "organisation_schema"))
    s = s.with_document("organisation_instance", "id: https://example.org/org/globex\nname: Globex\n")
    s = s.with_document(
        "organisation_schema",
        "'@context':\n  schema: https://schema.org/\n  id: '@id'\n  name: schema:name\ntitle: Organisation\n",
    )
    employee = {
        "$schema": data.EMPLOYEE_SCHEMA_IRI,
        "id": "https://example.org/person/bob",
        "full_name": "Bob",
        "email": "mailto:bob@example.org",
        "employed_at": "https://example.org/org/globex",
    }
    doc_id = "person_example_1"
    return s.evolve(
        documents=s.documents.set(doc_id, d.dump(employee, "yaml")),
        formats=s.formats.set(doc_id, "yaml"),
        decorations=s.decorations.set(doc_id, ()),
        added_examples=(doc_id,),
    )


def test_employee_nodes_and_edges():
    s = employee_state()
    s = s.with_document("organisation_instance", "$schema: https://example.org/schema/Organisation\n"
                        "id: https://example.org/org/globex\nname: Globex\n")
    nodes, edges = gm.build(s)
    by_id = {n["id"]: n for n in nodes}
    schema_node = by_id[data.EMPLOYEE_SCHEMA_IRI]
    assert schema_node["label"] == "Employee" and schema_node["color"] == data.DOC_COLORS["employee_schema"]
    bob = by_id["https://example.org/person/bob"]
    assert bob["label"] == "Bob"
    assert bob["details"] == {"foaf:name": "Bob", "foaf:mbox": "mailto:bob@example.org"}
    assert any(e["kind"] == "has_schema" and e["from"] == bob["id"] and e["to"] == schema_node["id"] for e in edges)
    org = "https://example.org/org/globex"
    member = [e for e in edges if e["label"] == "foaf:member"]
    works = [e for e in edges if e["label"] == "schema:worksFor"]
    assert [(e["from"], e["to"], e["property"]) for e in member] == [(org, bob["id"], "employed_at")]
    assert [(e["from"], e["to"], e["property"]) for e in works] == [(bob["id"], org, "employed_at")]


def test_employee_close_match_edge_is_marked():
    s = employee_state()
    _, edges = gm.build(s)
    org = "https://example.org/org/globex"
    bob = "https://example.org/person/bob"
    works = [e for e in edges if e["label"] == "schema:worksFor"]
    assert len(works) == 1
    assert works[0]["match"] == "closeMatch" and "dashes" not in works[0]
    assert (works[0]["from"], works[0]["to"], works[0]["kind"]) == (bob, org, "property")
    assert works[0]["callback_name_dict"] == {"delete": "Delete link"}
    member = [e for e in edges if e["label"] == "foaf:member"]
    assert member == [{
        "id": "property:person_example_1:employed_at",
        "from": org,
        "to": bob,
        "label": "foaf:member",
        "arrows": "to",
        "kind": "property",
        "property": "employed_at",
        "callback_name_dict": {"delete": "Delete link"},
    }]
    # email (closeMatch schema:email) is a literal, so it gives no edge
    assert not any(e.get("property") == "email" for e in edges)


def test_employee_delete_link_and_rename():
    s = employee_state()
    s = s.with_document("organisation_instance", "$schema: https://example.org/schema/Organisation\n"
                        "id: https://example.org/org/globex\nname: Globex\n")
    new, error = gm.apply_graph_edit(
        s, {"type": "delete_link", "source_doc_id": "person_example_1", "property_key": "employed_at"}
    )
    assert error is None
    assert "employed_at" not in d.parse(new.text("person_example_1"), "yaml")
    new, error = gm.apply_graph_edit(
        s, {"type": "set_value", "doc_id": "person_example_1", "key": "full_name", "value": "Robert"}
    )
    assert error is None
    nodes, _ = gm.build(new)
    assert next(n for n in nodes if n["doc_id"] == "person_example_1")["label"] == "Robert"
    _, error = gm.apply_graph_edit(s, {"type": "set_value", "doc_id": "employee_schema", "key": "x", "value": 1})
    assert error


def test_initial_state_has_employee_schema():
    s = initial_state()
    assert "employee_schema" in s.documents
    assert "employee_schema" not in s.visible_editors
    assert data.DOC_IDS == ("person_instance", "person_schema", "organisation_instance", "organisation_schema")


@pytest.mark.parametrize(
    ("prop", "expected"),
    [
        ({"x-oold-range": "https://example.org/schema/Organisation"}, {"https://example.org/schema/Organisation"}),
        ({"x-oold-range": {"allOf": [{"x-oold-ref": "a"}]}}, {"a"}),
        # all of two schemas at once: the exact $schema cannot show it, so no restriction
        ({"x-oold-range": {"allOf": [{"x-oold-ref": "a"}, {"x-oold-ref": "b"}]}}, None),
        ({"x-oold-range": {"anyOf": [{"x-oold-ref": "a"}, {"x-oold-ref": "b"}]}}, {"a", "b"}),
        # an item with another constraint is not a plain reference
        ({"x-oold-range": {"anyOf": [{"x-oold-ref": "a", "type": "object"}]}}, None),
        ({"x-oold-range": {"allOf": [{"type": "object"}], "anyOf": [{"x-oold-ref": "a"}]}}, None),
        ({"type": "string"}, None),
        (None, None),
        ({"x-oold-range": {"allOf": [{"$ref": "a"}]}}, None),
        ({"x-oold-range": {"oneOf": [{"x-oold-ref": "a"}]}}, None),
        ({"x-oold-range": 5}, None),
    ],
)
def test_allowed_schema_iris(prop, expected):
    assert gm.allowed_schema_iris(prop) == expected


def test_detail_shows_the_document_value_not_the_resolved_iri():
    from oold_playground.core import actions as a

    s = a.add_second_node(a.insert_schema_reference(initial_state()))
    s = a.edit_text(s, "organisation_instance", s.text("organisation_instance") + "url: acme.disney.org\n", ())
    node = next(n for n in gm.build(s)[0] if n["doc_id"] == "organisation_instance")
    assert node["details"]["schema:url"] == "acme.disney.org"

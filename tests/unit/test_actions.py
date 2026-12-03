from oold_playground import data
from oold_playground.core import actions as a
from oold_playground.core import documents as d
from oold_playground.core import guide
from oold_playground.core import graph_model as gm
from oold_playground.core import linked_data
from oold_playground.core import validation
from oold_playground.core.history import History
from oold_playground.core.state import STEP_ADD_MORE, initial_state

BLUE, RED, GREEN = "#1f5fd6", "#d00000", "#008000"


def commit(history, state, action, *args):
    """What the controller does: push the old state only when the action changed something."""
    new = action(state, *args)
    if new != state:
        history.push(state)
    return new


def parsed(state, doc_id):
    return d.parse(state.text(doc_id), state.fmt(doc_id))


def fix_age(state):
    """Remove the quotes around the age in the Person instance (the exercise of step 2)."""
    text = state.text("person_instance").replace("age: '32'", "age: 32")
    return a.edit_text(state, "person_instance", text, state.blocks("person_instance"))


def test_step_1():
    s = a.insert_schema_reference(initial_state())
    assert parsed(s, "person_instance")["$schema"] == data.PERSON_SCHEMA_IRI
    assert s.blocks("person_instance") == ((1, 1, BLUE),)
    assert "person_schema" in s.expanded_editors
    assert len(gm.build(s)[0]) == 2


def test_step_2_and_3():
    s = a.insert_schema_reference(initial_state())
    s = a.insert_context(s)
    assert s.blocks("person_schema")[0][2] == RED
    s = a.insert_json_schema(s)
    assert [b[2] for b in s.blocks("person_schema")] == [RED, GREEN]
    schema = parsed(s, "person_schema")
    assert schema["required"] == ["id", "name"]
    assert set(s.completed_steps) == {"schema_reference", "context", "json_schema"}


def test_step_3_makes_validation_active():
    s = a.insert_json_schema(a.insert_schema_reference(initial_state()))
    s = a.edit_text(s, "person_instance", s.text("person_instance").replace("name: Alice", "name: 42"), s.blocks("person_instance"))
    schema = gm.schema_for(s, parsed(s, "person_instance"))
    r = validation.validate(s.text("person_instance"), "yaml", schema)
    assert (r.kind, r.line, r.path) == ("schema_error", 3, "name")


def test_repeated_steps_change_nothing():
    s = initial_state()
    for action in (a.insert_schema_reference, a.insert_context, a.insert_json_schema, a.add_second_node, a.link_both):
        s = action(s)
        assert action(s) == s


def test_repeated_step_after_collapse_does_not_expand_again():
    s = a.insert_schema_reference(initial_state())
    s = s.evolve(expanded_editors=())
    assert a.insert_schema_reference(s) == s


def test_add_second_node():
    s = a.add_second_node(initial_state())
    assert {"organisation_instance", "organisation_schema"} <= set(s.visible_editors)
    nodes, edges = gm.build(s)
    assert len(nodes) == 3 and len(edges) == 1


def test_link_both_requires_second_node():
    s = initial_state()
    assert a.link_both(s) == s


def test_link_both_inserts_everywhere():
    s = a.add_second_node(a.insert_json_schema(a.insert_context(a.insert_schema_reference(initial_state()))))
    s = a.link_both(s)
    assert parsed(s, "person_instance")["works_for"] == data.ACME_IRI
    assert parsed(s, "person_schema")["@context"]["works_for"]["@type"] == "@id"
    assert "works_for" in parsed(s, "person_schema")["properties"]
    assert s.blocks("person_instance")[-1][2] == BLUE
    nodes, edges = gm.build(s)
    assert len(nodes) == 4
    assert sorted(e["label"] for e in edges) == ["HasSchema", "HasSchema", "schema:worksFor"]


def test_link_both_with_syntax_error_changes_nothing():
    s = a.add_second_node(a.insert_context(a.insert_schema_reference(initial_state())))
    s = s.with_document("person_schema", "a: [")
    assert a.link_both(s) == s


def test_add_example_needs_link_both_and_stops_at_five():
    s = initial_state()
    assert a.add_example(s, "person") == s
    s = a.link_both(a.add_second_node(a.insert_json_schema(a.insert_context(a.insert_schema_reference(s)))))
    for i in range(1, 6):
        s = a.add_example(s, "person")
        assert s.added_examples[-1] == f"person_example_{i}"
    assert a.add_example(s, "person") == s
    assert a.next_example_number(s, "person") is None
    s = a.add_example(s, "organisation")
    assert s.added_examples[-1] == "organisation_example_1"
    nodes, edges = gm.build(s)
    assert len([n for n in nodes if n["kind"] == "example"]) == 6
    assert len([e for e in edges if e["label"] == "schema:worksFor"]) == 6


def test_deleted_example_number_is_reused():
    s = a.link_both(a.add_second_node(a.insert_context(a.insert_schema_reference(initial_state()))))
    s = a.add_example(a.add_example(s, "person"), "person")
    s = a.graph_edit(s, {"type": "delete_example", "doc_id": "person_example_1"})
    assert a.add_example(s, "person").added_examples == ("person_example_2", "person_example_1")


def test_edit_text_stores_decorations_as_given():
    s = a.insert_context(a.insert_schema_reference(initial_state()))
    new = a.edit_text(s, "person_schema", s.text("person_schema") + "x: 1\n", [(2, 3, GREEN)])
    assert new.blocks("person_schema") == ((2, 3, GREEN),)
    assert new.text("person_schema").endswith("x: 1\n")
    assert a.edit_text(new, "person_schema", new.text("person_schema"), [(2, 3, GREEN)]) == new


def test_edit_text_with_changed_decorations_only():
    s = a.insert_schema_reference(initial_state())
    new = a.edit_text(s, "person_instance", s.text("person_instance"), [])
    assert new.blocks("person_instance") == () and new != s


def test_switch_format_round_trip_and_clears_blocks():
    s = a.insert_context(a.insert_schema_reference(initial_state()))
    before = parsed(s, "person_schema")
    j = a.switch_format(s, "person_schema", "json")
    assert j.fmt("person_schema") == "json" and j.blocks("person_schema") == ()
    assert parsed(j, "person_schema") == before
    back = a.switch_format(j, "person_schema", "yaml")
    assert parsed(back, "person_schema") == before and back.fmt("person_schema") == "yaml"
    assert a.switch_format(s, "person_schema", "yaml") == s


def test_switch_format_with_syntax_error_changes_nothing():
    s = initial_state().with_document("person_instance", "a: [")
    assert a.switch_format(s, "person_instance", "json") == s


def test_snippet_insert_after_format_switch_in_json():
    s = a.switch_format(initial_state(), "person_schema", "json")
    s = a.insert_context(s)
    assert s.fmt("person_schema") == "json" and "@context" in parsed(s, "person_schema")
    assert s.blocks("person_schema")[0][2] == RED


def test_graph_edit_rename_and_reject():
    s = a.link_both(a.add_second_node(fix_age(a.insert_json_schema(a.insert_context(a.insert_schema_reference(initial_state()))))))
    s2 = a.graph_edit(s, {"type": "rename", "doc_id": "person_instance", "name": "Alicia"})
    assert parsed(s2, "person_instance")["name"] == "Alicia"
    s3 = a.graph_edit(s, {"type": "set_value", "doc_id": "person_instance", "key": "name", "value": 5})
    assert s3.documents == s.documents and s3.graph_message


def test_full_sequence_with_undo_back_to_initial():
    h = History()
    s = initial_state()
    seen = [s]
    for action in (a.insert_schema_reference, a.insert_context, a.insert_json_schema, a.add_second_node, a.link_both):
        s = commit(h, s, action)
        seen.append(s)
    assert len(h) == 5 and len(set(seen)) == 6
    assert len(gm.build(s)[0]) == 4
    for expected in reversed(seen[:-1]):
        s = h.undo()
        assert s == expected
    assert s == initial_state() and not h.can_undo
    assert len(gm.build(s)[0]) == 1


def test_repeating_step_1_keeps_history_length():
    h = History()
    s = commit(h, initial_state(), a.insert_schema_reference)
    assert len(h) == 1
    s = commit(h, s, a.insert_schema_reference)
    assert len(h) == 1


def test_link_both_without_context_step_expands_to_full_iri():
    s = a.link_both(a.add_second_node(a.insert_schema_reference(initial_state())))
    context = parsed(s, "person_schema")["@context"]
    assert context["schema"] == "https://schema.org/"
    schemas = gm.schema_documents(s)
    expanded = linked_data.expand(parsed(s, "person_instance"), schemas)[0]
    assert expanded["https://schema.org/worksFor"] == [{"@id": data.ACME_IRI}]
    assert any(e["label"] == "schema:worksFor" for e in gm.build(s)[1])


def test_repeated_step_keeps_graph_message_and_adds_no_history_entry():
    s = a.link_both(a.add_second_node(a.insert_json_schema(a.insert_context(a.insert_schema_reference(initial_state())))))
    s = a.graph_edit(s, {"type": "set_value", "doc_id": "person_instance", "key": "name", "value": 42})
    assert s.graph_message
    history = History()
    for action in (a.insert_schema_reference, a.insert_context, a.insert_json_schema, a.add_second_node, a.link_both):
        assert commit(history, s, action) == s
    assert s.graph_message and not history.can_undo


def test_first_step_clears_graph_message():
    s = a.graph_edit(initial_state(), {"type": "rename", "doc_id": "person_instance", "name": "X"})
    assert s.graph_message
    assert a.insert_schema_reference(s).graph_message is None


def test_copy_insert_collapses_the_snippet_card_and_undo_restores_it():
    s0 = initial_state().evolve(expanded_snippets=("json_schema", "context"))
    s1 = a.insert_json_schema(s0)
    assert s1.expanded_snippets == ("context",)
    assert a.insert_context(s1).expanded_snippets == ()
    h = History()
    h.push(s0)
    assert h.undo().expanded_snippets == ("json_schema", "context")


def test_repeated_copy_insert_collapses_an_expanded_card_again():
    s = a.insert_json_schema(initial_state())
    expanded = s.evolve(expanded_snippets=("json_schema",))
    again = a.insert_json_schema(expanded)
    assert again.expanded_snippets == () and again.documents == s.documents
    assert a.insert_json_schema(again) == again


def test_copy_insert_with_syntax_error_keeps_the_card_expanded():
    s = a.edit_text(initial_state().evolve(expanded_snippets=("context",)), "person_schema", "a: [1\n", ())
    assert a.insert_context(s).expanded_snippets == ("context",)


def test_add_second_node_colors_organisation_schema_like_person_schema():
    s = a.add_second_node(initial_state())
    text = s.text("organisation_schema")
    assert text == data.document_text("organisation_schema")
    lines = text.splitlines()
    red, green = s.blocks("organisation_schema")
    assert red[2] == "#d00000" and green[2] == "#008000"
    assert lines[red[0] - 1] == "'@context':" and red[1] == green[0] - 3
    # title and type stay without a block, as in the Person schema
    assert lines[red[1] : green[0] - 1] == ["title: Organisation", "type: object"]
    assert lines[green[0] - 1] == "required:" and green[1] == len(lines)
    assert a.add_second_node(s) == s


def test_organisation_schema_blocks_after_format_switch_and_edit():
    s = a.add_second_node(initial_state())
    assert a.switch_format(s, "organisation_schema", "json").blocks("organisation_schema") == ()
    assert a.switch_format(s, "organisation_schema", "json").text("organisation_schema").startswith("{")
    red, green = s.blocks("organisation_schema")
    edited = a.edit_text(s, "organisation_schema", s.text("organisation_schema"), [green])
    assert edited.blocks("organisation_schema") == (green,)
    h = History()
    h.push(initial_state())
    assert h.undo().blocks("organisation_schema") == ()


def linked_state():
    return a.link_both(a.add_second_node(a.insert_json_schema(a.insert_context(a.insert_schema_reference(initial_state())))))


def test_add_example_records_step_6_once_and_undo_removes_it():
    s = linked_state()
    assert STEP_ADD_MORE not in s.completed_steps
    h = History()
    s1 = commit(h, s, a.add_example, "person")
    s2 = commit(h, s1, a.add_example, "organisation")
    # a Person and an Organisation are not enough: the Employee is missing
    assert STEP_ADD_MORE not in s1.completed_steps and STEP_ADD_MORE not in s2.completed_steps
    s3 = commit(h, s2, a.add_example, "person")
    assert STEP_ADD_MORE in s3.completed_steps
    assert STEP_ADD_MORE in a.add_example(s3, "organisation").completed_steps
    assert h.undo() == s2 and STEP_ADD_MORE not in s2.completed_steps
    assert h.undo() == s1 and h.undo() == s
    assert a.add_example(initial_state(), "person").completed_steps == frozenset()


def test_new_person_links_to_acme_without_example_organisation():
    s = a.add_example(linked_state(), "person")
    assert parsed(s, "person_example_1")["works_for"] == data.ACME_IRI
    s = a.add_example(s, "person")
    assert parsed(s, "person_example_2")["works_for"] == data.ACME_IRI


def test_organisation_needs_a_person_example_first():
    s = linked_state()
    assert a.add_example(s, "organisation") == s
    assert a.add_example(a.add_example(s, "person"), "organisation") != a.add_example(s, "person")


def test_new_person_links_to_the_newest_example_organisation():
    s = a.add_example(a.add_example(linked_state(), "person"), "organisation")
    s = a.add_example(a.add_example(s, "organisation"), "person")
    assert parsed(s, "person_example_2")["employed_at"] == parsed(s, "organisation_example_2")["id"]
    # the newest by order of addition, not by number: number 1 is free again and added last
    s = a.graph_edit(s, {"type": "delete_example", "doc_id": "organisation_example_1"})
    s = a.add_example(s, "organisation")
    assert s.added_examples[-1] == "organisation_example_1"
    s = a.add_example(s, "person")
    assert parsed(s, "person_example_3")["employed_at"] == parsed(s, "organisation_example_1")["id"]
    # an earlier person keeps its link
    assert parsed(s, "person_example_2")["employed_at"] == parsed(s, "organisation_example_2")["id"]


def test_new_person_falls_back_to_acme_when_all_example_organisations_are_deleted():
    s = a.add_example(a.add_example(linked_state(), "person"), "organisation")
    s = a.graph_edit(s, {"type": "delete_example", "doc_id": "organisation_example_1"})
    s = a.add_example(s, "person")
    assert parsed(s, "person_example_1")["works_for"] == data.ACME_IRI


def test_example_person_links_appear_as_worksfor_edges_and_stay_valid():
    s = a.add_example(a.add_example(linked_state(), "person"), "organisation")
    s = a.add_example(a.add_example(s, "person"), "person")
    org_iri = parsed(s, "organisation_example_1")["id"]
    nodes, edges = gm.build(s)
    links = [e for e in edges if e["label"] == "schema:worksFor" and e["to"] == org_iri]
    assert len(links) == 2
    for doc_id in ("person_example_2", "person_example_3"):
        result = validation.validate(s.text(doc_id), s.fmt(doc_id), parsed(s, "employee_schema"))
        assert result.kind == validation.VALID, result


def test_add_example_collapses_the_four_documents_and_undo_restores_them():
    s = linked_state()
    assert {"person_instance", "person_schema", "organisation_instance", "organisation_schema"} <= set(s.expanded_editors)
    h = History()
    s2 = commit(h, s, a.add_example, "person")
    assert not set(s2.expanded_editors) & set(data.DOC_IDS)
    assert h.undo() == s


def _ready_state():
    return a.link_both(a.add_second_node(a.insert_json_schema(a.insert_context(a.insert_schema_reference(initial_state())))))


def test_person_example_is_person_before_and_employee_after_organisation_example():
    s = _ready_state()
    s = a.add_example(s, "person")
    person = parsed(s, "person_example_1")
    assert person["$schema"] == data.PERSON_SCHEMA_IRI
    assert "works_for" in person and "employed_at" not in person
    s = a.add_example(s, "organisation")
    org_id = parsed(s, "organisation_example_1")["id"]
    s = a.add_example(a.add_example(s, "person"), "person")
    employee = parsed(s, "person_example_2")
    assert employee["$schema"] == data.EMPLOYEE_SCHEMA_IRI
    assert employee["employed_at"] == org_id
    assert employee["full_name"]
    assert employee["job_title"] == data.example_documents("person")[1]["job_title"]
    assert "name" not in employee and "works_for" not in employee
    assert parsed(s, "person_example_3")["email"].startswith("mailto:")


def test_step_6_needs_person_organisation_and_employee():
    s = a.add_example(linked_state(), "person")
    assert guide.add_more_tasks(s) == (True, False, False)
    s = a.add_example(s, "organisation")
    assert guide.add_more_tasks(s) == (True, True, False) and STEP_ADD_MORE not in s.completed_steps
    s = a.add_example(s, "person")
    assert guide.add_more_tasks(s) == (True, True, True) and STEP_ADD_MORE in s.completed_steps
    assert parsed(s, "person_example_2")["$schema"] == data.EMPLOYEE_SCHEMA_IRI

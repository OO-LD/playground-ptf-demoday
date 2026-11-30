"""Schema editor card next to the node details, link selects, Employee schema."""

import time

from conftest import BLUE, INSTANCE_NODE_TEXT, PERSON_SCHEMA, SCHEMA_EDITOR, SCHEMA_NODE_TEXT, YELLOW
from oold_playground import data
from playwright.sync_api import expect

PERSONS, ORGANISATIONS = "Add more Persons", "Add more Organisations"


def editor_visible(pg) -> bool:
    return pg.card(SCHEMA_EDITOR).locator(".monaco-editor:visible").count() > 0


def test_schema_node_binds_the_schema_editor(pg):
    pg.run_steps(3)
    assert not editor_visible(pg)
    pg.click_node(BLUE)
    pg.card("Node details").get_by_text(SCHEMA_NODE_TEXT, exact=True).wait_for()
    pg.card(SCHEMA_EDITOR).locator(".monaco-editor").first.wait_for(state="visible")
    left = pg.text(PERSON_SCHEMA)
    pg.wait_text(SCHEMA_EDITOR, lambda t: t == left)
    pg.wait_validation(SCHEMA_EDITOR, "Valid")
    # an instance node has no editor
    pg.click_node(YELLOW)
    pg.card("Node details").get_by_text("(instance)").wait_for()
    pg.page.get_by_text(INSTANCE_NODE_TEXT, exact=True).wait_for()
    assert not editor_visible(pg)


def test_edit_in_the_schema_editor_keeps_the_left_blocks(pg):
    pg.run_steps(3)
    pg.expand(PERSON_SCHEMA)
    before = pg.blocks(PERSON_SCHEMA)
    assert before
    pg.click_node(BLUE)
    original = pg.text(PERSON_SCHEMA)
    pg.wait_text(SCHEMA_EDITOR, lambda t: t == original)
    pg.set_text(SCHEMA_EDITOR, "# edited\n" + original)
    pg.wait_text(PERSON_SCHEMA, lambda t: t.startswith("# edited\n"))
    assert pg.text(PERSON_SCHEMA) == pg.text(SCHEMA_EDITOR)
    assert pg.blocks(PERSON_SCHEMA) == [(c, s + 1, e + 1) for c, s, e in before]
    assert pg.blocks(SCHEMA_EDITOR) == []
    # an edit in the left box shows in the schema editor
    pg.set_text(PERSON_SCHEMA, "# left\n" + pg.text(PERSON_SCHEMA))
    pg.wait_text(SCHEMA_EDITOR, lambda t: t.startswith("# left\n"))


def test_invalid_text_in_the_schema_editor_shows_a_syntax_error(pg):
    pg.run_steps(3)
    pg.click_node(BLUE)
    pg.wait_text(SCHEMA_EDITOR, lambda t: "properties" in t)
    pg.set_text(SCHEMA_EDITOR, "a: [1\n")
    pg.wait_validation(SCHEMA_EDITOR, "Syntax error")


def test_there_is_no_add_link_card(pg):
    pg.run_steps(5)
    assert pg.page.get_by_text("Add link").count() == 0


def test_employee_schema_and_both_edges(pg):
    pg.run_steps(5)
    pg.click(PERSONS)
    pg.expect_graph(5, 5)
    pg.click(ORGANISATIONS)
    pg.expect_graph(6, 6)
    pg.click(PERSONS)
    pg.expect_graph(8, 9)
    graph = pg.wait_graph_data(lambda g: len(g["edges"]) == 9)
    assert any(n["kind"] == "schema" and n["label"] == "Employee" for n in graph["nodes"])
    labels = {e["label"] for e in pg.edges("property")}
    assert {"foaf:member", "schema:worksFor"} <= labels
    member = next(e for e in pg.edges("property") if e["label"] == "foaf:member")
    works_for = next(e for e in pg.edges("property") if e["label"] == "schema:worksFor" and e["from"] == member["to"])
    assert works_for["to"] == member["from"]


def test_link_select_moves_the_edge(pg):
    pg.run_steps(5)
    pg.click_node(YELLOW)  # only the main Person is yellow here; it stays selected after the next clicks
    pg.link_select("works_for").wait_for()
    pg.click(PERSONS)
    pg.click(ORGANISATIONS)
    pg.expect_graph(6, 6)
    end = time.time() + 15
    while len(pg.link_options("works_for")) < 3 and time.time() < end:
        time.sleep(0.2)
    options = pg.link_options("works_for")
    assert options[:2] == ["(none)", "ACME Inc."] and len(options) == 3
    assert pg.link_select("works_for").input_value() != ""
    other = options[2]
    pg.choose_link("works_for", other)
    old_select = pg.link_select("works_for").element_handle()
    pg.apply_details()
    pg.wait_graph_data(lambda g: any(e["to"] != data.ACME_IRI for e in g["edges"] if e["label"] == "schema:worksFor"))
    # only the first added Person still works for ACME Inc.
    assert [e["to"] for e in pg.edges("property")].count(data.ACME_IRI) == 1
    # "(none)" removes the link
    # the node stays selected; wait until the form is rebuilt and its select shows the new target
    old_select.wait_for_element_state("hidden", timeout=15000)
    expect(pg.link_select("works_for").locator("option:checked")).to_have_text(other)
    pg.choose_link("works_for", "(none)")
    pg.apply_details()
    pg.wait_graph_data(lambda g: len([e for e in g["edges"] if e["kind"] == "property"]) == 1)


def test_works_for_select_offers_only_organisations(pg):
    pg.run_steps(5)
    pg.click_node(YELLOW)  # only the main Person is yellow here; it stays selected after the next clicks
    pg.link_select("works_for").wait_for()
    pg.click(PERSONS)
    pg.click(ORGANISATIONS)
    pg.click(PERSONS)
    graph = pg.wait_graph_data(lambda g: len([n for n in g["nodes"] if n["kind"] != "schema"]) == 5)
    organisations = {n["label"] for n in graph["nodes"] if n["kind"] != "schema" and "/org/" in n["id"]}
    persons = {n["label"] for n in graph["nodes"] if n["kind"] != "schema" and "/person/" in n["id"]}
    # The options do not change when the range works, so there is no change to wait for. Read them
    # repeatedly for 3 seconds: a Person label in any read means the range is not applied.
    end = time.time() + 3
    while time.time() < end:
        options = pg.link_options("works_for")
        assert not persons & set(options), options
        time.sleep(0.2)
    assert options[0] == "(none)" and set(options[1:]) == organisations

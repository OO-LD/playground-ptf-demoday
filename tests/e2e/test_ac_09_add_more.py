"""AC 9: "Add more Persons" and "Add more Organisations"."""

import time

from conftest import ORG_INSTANCE, ORG_SCHEMA, PERSON_INSTANCE, PERSON_SCHEMA
from oold_playground import data
from playwright.sync_api import expect

PERSONS, ORGANISATIONS = "Add more Persons", "Add more Organisations"


def test_add_more_persons_and_organisations(pg):
    # disabled until step 5 is done ("Link both")
    assert not pg.is_enabled(PERSONS) and not pg.is_enabled(ORGANISATIONS)
    pg.run_steps(1)
    pg.click("Add a second node")
    pg.expect_graph(4, 2)
    assert not pg.is_enabled(PERSONS) and not pg.is_enabled(ORGANISATIONS)
    pg.click("Link both")
    pg.expect_graph(4, 3)
    # Organisations need a Person example first
    assert pg.is_enabled(PERSONS) and not pg.is_enabled(ORGANISATIONS)

    # each person: one node, the HasSchema edge and the schema:worksFor edge to ACME
    nodes, edges = pg.graph()
    for clicks in range(1, 6):
        pg.click(PERSONS)
        pg.expect_graph(nodes + clicks, edges + 2 * clicks)
        button = expect(pg.page.get_by_role("button", name=PERSONS, exact=True))
        button.to_be_enabled() if clicks < 5 else button.to_be_disabled()
    nodes, edges = pg.graph()
    assert (nodes, edges) == (9, 13)
    pg.wait_graph_data(lambda g: len(g["edges"]) == 13)
    graph = pg.graph_data()
    labels = {n["id"]: n["label"] for n in graph["nodes"]}
    works_for = [e for e in pg.edges("property") if e["label"] == "schema:worksFor"]
    assert all(e["to"] == data.ACME_IRI for e in works_for)
    persons = [n["id"] for n in graph["nodes"] if n["kind"] in ("instance", "example") and n["color"] == "#e6c300"]
    assert len(persons) == 6, labels
    assert sorted(e["from"] for e in works_for) == sorted(persons)

    # each organisation: one node and the HasSchema edge, no worksFor edge
    for clicks in range(1, 6):
        pg.click(ORGANISATIONS)
        pg.expect_graph(nodes + clicks, edges + clicks)
        assert pg.is_enabled(ORGANISATIONS) == (clicks < 5)
    assert pg.graph() == (14, 18)
    assert not pg.is_enabled(PERSONS) and not pg.is_enabled(ORGANISATIONS)
    # the entities are in the graph (persons without the context of step 3 are labeled by the id)
    labels = [n["label"] for n in pg.graph_data()["nodes"]]
    for name in ("bob", "frank", "ACME Inc.", "Globex Corp.", "Stark Industries"):
        assert name in labels, labels


def badge_with_check(pg) -> bool:
    """Badge 6 sits left of the "Add more Persons" button (same line, within 60 px) and shows a check mark."""
    button = pg.page.get_by_role("button", name=PERSONS, exact=True).bounding_box()
    checks = [c.bounding_box() for c in pg.page.locator(".pl-check").all() if c.is_visible()]
    return any(abs(c["y"] + c["height"] / 2 - (button["y"] + button["height"] / 2)) < 20 and 0 < button["x"] - c["x"] < 60 for c in checks)


def test_step_6_badge_check_mark_and_collapse(pg):
    pg.run_steps(5)
    for title in (PERSON_INSTANCE, PERSON_SCHEMA, ORG_INSTANCE, ORG_SCHEMA):
        pg.expand(title)
        assert pg.card_expanded(title)
    assert not badge_with_check(pg)
    pg.click(PERSONS)
    pg.expect_graph(5, 5)
    # the four document boxes collapse
    for title in (PERSON_INSTANCE, PERSON_SCHEMA, ORG_INSTANCE, ORG_SCHEMA):
        end = time.time() + 15
        while pg.card_expanded(title) and time.time() < end:
            time.sleep(0.1)
        assert not pg.card_expanded(title), title
    # step 6 needs a Person, an Organisation and an Employee
    assert not badge_with_check(pg)
    pg.click(ORGANISATIONS)
    pg.expect_graph(6, 6)
    assert not badge_with_check(pg)
    pg.click(PERSONS)
    # the Employee brings its schema node, HasSchema, foaf:member and schema:worksFor
    pg.expect_graph(8, 9)
    pg.page.locator(".pl-check").first.wait_for()
    assert badge_with_check(pg)
    for _ in range(3):
        pg.click("Undo")
    pg.expect_graph(4, 3)
    for title in (PERSON_INSTANCE, PERSON_SCHEMA, ORG_INSTANCE, ORG_SCHEMA):
        pg.card(title).locator(".monaco-editor").first.wait_for(state="visible")
        assert pg.card_expanded(title), title


def test_new_person_links_to_the_newest_organisation(pg):
    pg.run_steps(5)
    pg.click(PERSONS)
    pg.expect_graph(5, 5)
    pg.click(ORGANISATIONS)
    pg.expect_graph(6, 6)
    pg.click(ORGANISATIONS)
    pg.expect_graph(7, 7)
    pg.click(PERSONS)
    # the new Person is an Employee: its schema node, HasSchema, foaf:member and schema:worksFor
    pg.expect_graph(9, 10)
    pg.wait_graph_data(lambda g: len(g["edges"]) == 10)
    graph = pg.graph_data()
    labels = {n["id"]: n["label"] for n in graph["nodes"]}
    works_for = [e for e in pg.edges("property") if e["label"] == "schema:worksFor"]
    targets = sorted(labels[e["to"]] for e in works_for)
    # Alice and the first added Person work for ACME Inc., the Employee for the second added Organisation (Initech)
    assert targets == ["ACME Inc.", "ACME Inc.", "Initech"], targets
    assert data.ACME_IRI in {e["to"] for e in works_for}

"""AC 9: "Add more Persons" and "Add more Organisations"."""

from oold_playground import data

PERSONS, ORGANISATIONS = "Add more Persons", "Add more Organisations"


def test_add_more_persons_and_organisations(pg):
    # disabled until step 4 is done ("Link both")
    assert not pg.is_enabled(PERSONS) and not pg.is_enabled(ORGANISATIONS)
    pg.run_steps(1)
    pg.click("Add a second node")
    pg.expect_graph(4, 2)
    assert not pg.is_enabled(PERSONS) and not pg.is_enabled(ORGANISATIONS)
    pg.click("Link both")
    pg.expect_graph(4, 3)
    assert pg.is_enabled(PERSONS) and pg.is_enabled(ORGANISATIONS)

    # each person: one node, the HasSchema edge and the schema:worksFor edge to ACME
    nodes, edges = pg.graph()
    for clicks in range(1, 6):
        pg.click(PERSONS)
        pg.expect_graph(nodes + clicks, edges + 2 * clicks)
        assert pg.is_enabled(PERSONS) == (clicks < 5)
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
    # the entities are listed (persons without the context of step 2 are labeled by the id) in the "Add link" form
    sources = pg.link_sources()
    for name in ("bob", "frank", "ACME Inc.", "Globex Corp.", "Stark Industries"):
        assert name in sources, sources

"""AC 9: "Add more Persons" and "Add more Organisations"."""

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

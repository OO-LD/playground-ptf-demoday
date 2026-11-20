"""AC 6: step 4, "Link both"."""

from conftest import CONTEXT_SNIPPET, PERSON_INSTANCE, PERSON_SCHEMA, SCHEMA_SNIPPET


def test_link_both(pg):
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    pg.copy_insert(CONTEXT_SNIPPET)
    pg.wait_text(PERSON_SCHEMA, lambda t: "@context" in t)
    pg.copy_insert(SCHEMA_SNIPPET)
    pg.wait_text(PERSON_SCHEMA, lambda t: "properties" in t)
    pg.click("Add a second node")
    pg.expect_graph(4, 2)
    pg.click("Link both")
    pg.expect_graph(4, 3)

    schema = pg.wait_text(PERSON_SCHEMA, lambda t: "works_for" in t)
    assert "schema:worksFor" in schema
    instance = pg.wait_text(PERSON_INSTANCE, lambda t: "works_for" in t)
    assert "works_for: https://example.org/org/acme" in instance
    # The edge schema:worksFor from Alice to ACME is one more edge (4 nodes, 3 edges). Its label and
    # direction are drawn on the canvas and are checked by the unit tests of the graph model.
    assert pg.graph() == (4, 3)

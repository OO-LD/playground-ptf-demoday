"""AC 5: step 4, "Add a second node"."""

from conftest import ORG_INSTANCE, ORG_SCHEMA


def test_second_node(pg):
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    pg.click("Add a second node")
    pg.expect_graph(4, 2)
    assert pg.card_shown(ORG_INSTANCE)
    assert pg.card_shown(ORG_SCHEMA)
    assert "name:" in pg.text(ORG_INSTANCE)
    assert pg.text(ORG_SCHEMA).strip()

"""AC 5: step 4, "Add a second node"."""

from oold_playground import data

from conftest import GREEN, ORG_INSTANCE, ORG_SCHEMA, RED


def test_second_node(pg):
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    pg.click("Add a second node")
    pg.expect_graph(4, 2)
    pg.page.get_by_text(ORG_INSTANCE, exact=True).first.wait_for(state="visible")
    assert pg.card_shown(ORG_INSTANCE)
    assert pg.card_shown(ORG_SCHEMA)
    assert "name:" in pg.text(ORG_INSTANCE)
    assert pg.text(ORG_SCHEMA).strip()
    # same color code as the Person schema: red @context, green schema part
    lines = pg.text(ORG_SCHEMA).splitlines()
    red, green = sorted(pg.blocks(ORG_SCHEMA), key=lambda b: b[1])
    assert red[0] == RED and green[0] == GREEN, (red, green)
    assert lines[red[1] - 1] == "'@context':" and red[2] == green[1] - 3
    assert lines[red[2] : green[1] - 1] == ["title: Organisation", "type: object"]
    assert lines[green[1] - 1] == "required:" and green[2] == len(lines)
    graph = pg.wait_graph_data(lambda g: len(g["edges"]) == 2)
    assert len(graph["nodes"]) == 4
    assert pg.edges() == [
        {"from": data.ACME_IRI, "to": data.ORGANISATION_SCHEMA_IRI, "label": "HasSchema", "kind": "has_schema"},
        {"from": data.ALICE_IRI, "to": data.PERSON_SCHEMA_IRI, "label": "HasSchema", "kind": "has_schema"},
    ]

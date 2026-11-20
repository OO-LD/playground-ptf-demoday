"""AC 2: step 1."""

from oold_playground import data

from conftest import BLUE, PERSON_INSTANCE, PERSON_SCHEMA


def test_schema_reference(pg):
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)

    text = pg.text(PERSON_INSTANCE)
    assert text.splitlines()[0] == "$schema: https://example.org/schema/Person"
    assert pg.blocks(PERSON_INSTANCE) == [(BLUE, 1, 1)]
    # the line is rendered with the blue class
    spans = pg.card(PERSON_INSTANCE).locator(f".view-line span.pl-deco-{BLUE}")
    assert spans.first.inner_text() == "$schema"

    assert pg.card_expanded(PERSON_SCHEMA)
    assert pg.graph() == (2, 1)
    assert pg.wait_graph_data(lambda g: len(g["edges"]) == 1)["edges"] == [
        {"from": data.ALICE_IRI, "to": data.PERSON_SCHEMA_IRI, "label": "HasSchema", "kind": "has_schema"}
    ]
    assert pg.validation(PERSON_INSTANCE).startswith("✅")

"""AC 6: step 5, "Link both"."""

from oold_playground import data

from conftest import BLUE, CONTEXT_SNIPPET, GREEN, PERSON_INSTANCE, PERSON_SCHEMA, RED, SCHEMA_SNIPPET


def color_at(blocks, line):
    return [color for color, start, end in blocks if start <= line <= end]


def test_link_both(pg):
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    pg.copy_insert(SCHEMA_SNIPPET)
    pg.wait_text(PERSON_SCHEMA, lambda t: "properties" in t)
    pg.copy_insert(CONTEXT_SNIPPET)
    pg.wait_text(PERSON_SCHEMA, lambda t: "@context" in t)
    pg.click("Add a second node")
    pg.expect_graph(4, 2)
    pg.click("Link both")
    pg.expect_graph(4, 3)

    schema = pg.wait_text(PERSON_SCHEMA, lambda t: "works_for" in t)
    assert "schema:worksFor" in schema
    instance = pg.wait_text(PERSON_INSTANCE, lambda t: "works_for" in t)
    assert "works_for: https://example.org/org/acme" in instance
    assert pg.graph() == (4, 3)
    pg.wait_graph_data(lambda g: len(g["edges"]) == 3)
    assert pg.edges("property") == [
        {"from": data.ALICE_IRI, "to": data.ACME_IRI, "label": "schema:worksFor", "kind": "property"}
    ]

    # the blocks that "Link both" inserts: red (context) and green (properties) in the Person
    # schema, blue in the Person instance
    schema_lines = schema.splitlines()
    works_for = [i + 1 for i, line in enumerate(schema_lines) if line.strip().startswith("works_for:")]
    assert len(works_for) == 2, schema
    blocks = pg.blocks(PERSON_SCHEMA)
    assert color_at(blocks, works_for[0]) == [RED], blocks
    assert color_at(blocks, works_for[1]) == [GREEN], blocks
    line = next(i + 1 for i, text in enumerate(instance.splitlines()) if text.startswith("works_for:"))
    assert color_at(pg.blocks(PERSON_INSTANCE), line) == [BLUE]

"""AC 3: step 3."""

from playwright.sync_api import expect

from conftest import CONTEXT_SNIPPET, PERSON_SCHEMA, RED, YELLOW


def test_context_snippet(pg):
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    pg.copy_insert(CONTEXT_SNIPPET)
    text = pg.wait_text(PERSON_SCHEMA, lambda t: "@context" in t)
    assert "name: schema:name" in text
    # "Insert snippet to schema" collapses the snippet card
    expect(pg.card(CONTEXT_SNIPPET).get_by_role("button", name="Insert snippet to schema")).to_be_hidden()

    blocks = pg.blocks(PERSON_SCHEMA)
    assert len(blocks) == 1 and blocks[0][0] == RED
    start, end = blocks[0][1:]
    block_lines = text.splitlines()[start - 1 : end]
    assert "@context" in block_lines[0]
    assert any("schema:name" in line for line in block_lines)

    pg.click_node(YELLOW)
    # the detail form labels a mapped field with the key and the compact IRI (AC 3)
    assert pg.detail_value("name (schema:name)") == "Alice"
    assert pg.detail_value("email (schema:email)") == "alice@example.org"

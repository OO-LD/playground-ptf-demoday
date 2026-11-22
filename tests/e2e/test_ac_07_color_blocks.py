"""AC 7: typing in a color block removes only that block, other blocks move with the text."""

import re

from conftest import CONTEXT_SNIPPET, GREEN, PERSON_SCHEMA, RED, SCHEMA_SNIPPET


def test_edit_in_block_and_new_line_above_block(pg):
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    pg.copy_insert(SCHEMA_SNIPPET)
    pg.wait_text(PERSON_SCHEMA, lambda t: "properties" in t)
    pg.copy_insert(CONTEXT_SNIPPET)
    pg.wait_text(PERSON_SCHEMA, lambda t: "@context" in t)
    before = pg.blocks(PERSON_SCHEMA)
    colors = [c for c, _, _ in before]
    assert RED in colors and GREEN in colors, before
    green_before = [b for b in before if b[0] == GREEN]

    # 1. type inside the red block (end of the line with schema:email)
    pg.card(PERSON_SCHEMA).locator(".view-line span", has_text="schema:email").first.click()
    pg.page.keyboard.press("End")
    pg.page.keyboard.type("x")
    pg.wait_text(PERSON_SCHEMA, lambda t: "schema:emailx" in t)
    pg.settle(1.5)
    after = pg.blocks(PERSON_SCHEMA)
    assert RED not in [c for c, _, _ in after], after
    assert after == green_before, (after, green_before)

    # 2. a new line above the green blocks (end of the line "title: Person") moves them down
    pg.card(PERSON_SCHEMA).locator(".view-line span", has_text=re.compile(r"^Person$")).first.click()
    pg.page.keyboard.press("End")
    pg.page.keyboard.press("Enter")
    pg.page.keyboard.type("description: d")
    pg.wait_text(PERSON_SCHEMA, lambda t: "description: d" in t)
    pg.settle(1.5)
    moved = pg.blocks(PERSON_SCHEMA)
    assert moved == [(c, s + 1, e + 1) for c, s, e in green_before], (moved, green_before)
    # the typed text has no color
    lines = pg.text(PERSON_SCHEMA).splitlines()
    typed = lines.index("description: d") + 1
    assert all(not (s <= typed <= e) for _, s, e in moved)

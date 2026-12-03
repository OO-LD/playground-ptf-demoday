"""AC 4: step 2."""

import re

from playwright.sync_api import expect

from conftest import GREEN, PERSON_INSTANCE, PERSON_SCHEMA, SCHEMA_SNIPPET


def test_json_schema_snippet(pg):
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    pg.copy_insert(SCHEMA_SNIPPET)
    text = pg.wait_text(PERSON_SCHEMA, lambda t: "properties" in t)
    assert "required" in text
    blocks = pg.blocks(PERSON_SCHEMA)
    assert blocks and all(color == GREEN for color, _, _ in blocks)
    # "Insert snippet to schema" collapses the snippet card
    expect(pg.card(SCHEMA_SNIPPET).get_by_role("button", name="Insert snippet to schema")).to_be_hidden()
    # the string "32" is not a number
    message = pg.wait_validation(PERSON_INSTANCE, r"^❌ Schema error")
    assert "(age)" in message, message
    pg.fix_age()

    # name: Alice -> name: 42
    pg.card(PERSON_INSTANCE).locator(".view-line span", has_text=re.compile(r"^Alice$")).first.dblclick()
    pg.page.keyboard.type("42")
    instance = pg.wait_text(PERSON_INSTANCE, lambda t: "name: 42" in t)
    line = [i for i, ln in enumerate(instance.splitlines(), 1) if ln.startswith("name:")][0]
    message = pg.wait_validation(PERSON_INSTANCE, r"^❌ Schema error")
    assert f"line {line} " in message, message
    assert "(name)" in message, message

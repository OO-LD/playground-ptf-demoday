"""F-44: a graph edit that makes a document invalid is rejected and the reason is shown."""

import re

from conftest import PERSON_INSTANCE, PERSON_SCHEMA, YELLOW


def test_invalid_graph_edit_is_rejected_with_reason(pg):
    pg.run_steps(3)
    # the schema now requires a non-empty name (one edit of the schema editor)
    schema = pg.text(PERSON_SCHEMA)
    changed = re.sub(r"(\n(\s+)name:\n\s+type: string\n)", lambda m: m.group(1) + m.group(2) + "  minLength: 1\n", schema)
    assert changed != schema, schema
    pg.set_text(PERSON_SCHEMA, changed)
    pg.wait_text(PERSON_SCHEMA, lambda t: "minLength: 1" in t)
    pg.wait_validation(PERSON_INSTANCE, r"^✅")
    before = pg.text(PERSON_INSTANCE)

    pg.click_node(YELLOW)
    assert pg.detail_value("name (schema:name)") == "Alice"
    pg.card("Node details").get_by_label("name (schema:name)", exact=True).fill("")
    pg.card("Node details").get_by_role("button", name="Apply", exact=True).click()

    # the reason is shown above the graph, the document is unchanged
    pg.page.get_by_text(re.compile(r"^⚠️ ❌ Schema error")).wait_for()
    message = pg.message()
    assert "(name)" in message, message
    pg.settle(1.0)
    assert pg.text(PERSON_INSTANCE) == before
    assert pg.graph() == (2, 1)
    pg.wait_validation(PERSON_INSTANCE, r"^✅")

    # a valid edit in the same form is accepted and clears the message
    pg.card("Node details").get_by_label("name (schema:name)", exact=True).fill("Alicia")
    pg.card("Node details").get_by_role("button", name="Apply", exact=True).click()
    pg.wait_text(PERSON_INSTANCE, lambda t: "name: Alicia" in t)
    assert pg.message() == ""

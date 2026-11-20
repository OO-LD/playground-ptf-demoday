"""AC 1: initial page."""

from conftest import CONTEXT_SNIPPET, ORG_INSTANCE, ORG_SCHEMA, PERSON_INSTANCE, PERSON_SCHEMA, SCHEMA_SNIPPET


def test_initial_page(pg):
    assert pg.card_shown(PERSON_INSTANCE) and pg.card_expanded(PERSON_INSTANCE)
    assert pg.card_shown(PERSON_SCHEMA) and not pg.card_expanded(PERSON_SCHEMA)
    for title, step in ((CONTEXT_SNIPPET, "2"), (SCHEMA_SNIPPET, "3")):
        assert pg.card_shown(title)
        assert not pg.card_expanded(title)
        assert step in pg.card(title).locator("span").first.inner_text()
    assert pg.graph() == (1, 0)
    assert not pg.card_shown(ORG_INSTANCE)
    assert not pg.card_shown(ORG_SCHEMA)
    assert "name: Alice" in pg.text(PERSON_INSTANCE)

"""AC 11: deleting the schema:worksFor edge in the graph removes works_for from the Person instance."""

from conftest import PERSON_INSTANCE, PERSON_SCHEMA, PURPLE, YELLOW


def test_delete_link_through_context_menu(pg):
    pg.run_steps(4)
    assert "works_for: https://example.org/org/acme" in pg.text(PERSON_INSTANCE)

    # right-click on the edge between Alice (yellow) and ACME (purple)
    pg.right_click_edge(YELLOW, PURPLE, "Delete link")
    pg.page.get_by_text("Delete link", exact=True).click()

    pg.expect_graph(4, 2)
    instance = pg.wait_text(PERSON_INSTANCE, lambda t: "works_for" not in t)
    assert "name: Alice" in instance and "email: alice@example.org" in instance
    # the schema keeps the mapping, only the value is removed
    assert "works_for" in pg.text(PERSON_SCHEMA)
    pg.wait_validation(PERSON_INSTANCE, r"^✅")

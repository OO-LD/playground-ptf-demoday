"""F-45: schema nodes are read-only in the graph: no editable form, no context menu. The schema is
edited in the "Schema editor" card."""

from conftest import BLUE, SCHEMA_NODE_TEXT, YELLOW


def test_schema_node_details_are_read_only(pg):
    pg.run_steps(3)
    pg.click_node(BLUE)
    details = pg.card("Node details")
    details.get_by_text(SCHEMA_NODE_TEXT, exact=True).wait_for()
    assert details.locator("input[type=text]").count() == 0
    assert details.get_by_role("button", name="Apply", exact=True).count() == 0


def test_schema_node_has_no_context_menu(pg):
    pg.run_steps(3)
    pg.right_click_node(BLUE)
    pg.settle(1.0)
    assert not pg.context_menu_visible()
    # the instance node of the editor document has no menu either (only example entities can be deleted)
    pg.right_click_node(YELLOW)
    pg.settle(1.0)
    assert not pg.context_menu_visible()

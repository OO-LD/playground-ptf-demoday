"""AC 10: a name change in the graph changes the editor, a name change in the editor changes the node label."""

from conftest import PERSON_INSTANCE, YELLOW


def test_rename_in_graph_changes_editor(pg):
    pg.run_steps(3)
    pg.wait_labels(lambda labels: "Alice" in labels)
    pg.click_node(YELLOW)
    assert pg.detail_value("name") == "Alice"
    pg.card("Node details").get_by_label("name", exact=True).fill("Alicia")
    pg.card("Node details").get_by_role("button", name="Apply", exact=True).click()

    text = pg.wait_text(PERSON_INSTANCE, lambda t: "name: Alicia" in t)
    assert "name: Alice\n" not in text
    # the node label changed: detail form heading and graph data
    pg.card("Node details").get_by_text("Alicia", exact=True).wait_for()
    pg.wait_labels(lambda labels: "Alicia" in labels and "Alice" not in labels)
    assert pg.graph() == (2, 1)


def test_rename_in_editor_changes_node_label(pg):
    pg.run_steps(3)
    # replace the end of the line "name: Alice" (5 characters) by "Zed"
    pg.card(PERSON_INSTANCE).locator(".view-line", has_text="name: Alice").first.click()
    pg.page.keyboard.press("End")
    for _ in range(len("Alice")):
        pg.page.keyboard.press("Backspace")
    pg.page.keyboard.type("Zed")
    pg.wait_text(PERSON_INSTANCE, lambda t: "name: Zed" in t)
    # the label is shown in the graph data and in the node details
    pg.wait_labels(lambda labels: "Zed" in labels)
    pg.click_node(YELLOW)
    assert pg.detail_value("name") == "Zed"
    assert pg.graph() == (2, 1)

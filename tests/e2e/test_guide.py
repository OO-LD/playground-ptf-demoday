"""Guide panel: the next step, the highlight of its control and the check marks (IMPROVEMENTS 1),
and the initial viewport (IMPROVEMENTS 2)."""

import time

from conftest import CONTEXT_SNIPPET, SCHEMA_SNIPPET


def heading(pg) -> str:
    return pg.page.locator("#pl-guide b").first.inner_text().strip()


def wait_heading(pg, expected: str) -> None:
    pg.page.locator("#pl-guide b", has_text=expected).first.wait_for()
    assert heading(pg) == expected


def wait_highlight(pg, fragment: str) -> None:
    """The control with the text (button name or card title) has the highlight class pl-next."""
    pg.page.locator(".pl-next", has_text=fragment).first.wait_for(state="attached")


def expect_no_highlight(pg, fragment: str) -> None:
    assert pg.page.locator(".pl-next", has_text=fragment).count() == 0


def test_guide_shows_the_primer_initially_and_step_1_after_next(pg):
    wait_heading(pg, "Step 0 (optional): Before you start")
    assert pg.page.locator("#pl-guide details").count() == 5
    assert pg.page.locator("#pl-guide details[open]").count() == 0
    pg.click(">")
    wait_heading(pg, "Step 1 of 6: Insert the schema reference")
    pg.click("<")
    wait_heading(pg, "Step 0 (optional): Before you start")
    pg.click(">")
    wait_heading(pg, "Step 1 of 6: Insert the schema reference")
    text = pg.page.locator("#pl-guide").inner_text()
    assert "What to do:" in text and "What you will see:" in text
    wait_highlight(pg, "Insert schema reference")
    assert len(pg.page.locator(".pl-next").all()) == 1


def test_guide_advances_after_each_step_and_goes_back_after_undo(pg):
    pg.click("Insert schema reference")
    wait_heading(pg, "Step 2 of 6: Add a JSON Schema")
    wait_highlight(pg, SCHEMA_SNIPPET)
    expect_no_highlight(pg, CONTEXT_SNIPPET)
    pg.copy_insert(SCHEMA_SNIPPET)
    wait_heading(pg, "Step 2 of 6: Add a JSON Schema")
    pg.page.locator("#pl-guide .pl-task[data-state=done]").first.wait_for()
    pg.fix_age()
    wait_heading(pg, "Step 3 of 6: Add a JSON-LD context")
    assert "alice" in pg.page.locator("#pl-guide").inner_text()
    wait_highlight(pg, CONTEXT_SNIPPET)
    expect_no_highlight(pg, SCHEMA_SNIPPET)
    pg.copy_insert(CONTEXT_SNIPPET)
    wait_heading(pg, "Step 4 of 6: Add a second node")
    wait_highlight(pg, "Add a second node")
    pg.click("Add a second node")
    wait_heading(pg, "Step 5 of 6: Link both")
    wait_highlight(pg, "Link both")
    pg.click("Link both")
    wait_heading(pg, "Step 6 of 6: Add more")
    wait_highlight(pg, "Add more Persons")
    expect_no_highlight(pg, "Add more Organisations")
    pg.click("Add more Persons")
    wait_highlight(pg, "Add more Organisations")
    pg.click("Add more Organisations")
    wait_highlight(pg, "Add more Persons")
    wait_heading(pg, "Step 6 of 6: Add more")
    pg.click("Add more Persons")
    wait_heading(pg, "All 6 steps are done, now explore")
    expect_no_highlight(pg, "Add more")
    pg.click("Undo")
    wait_heading(pg, "Step 6 of 6: Add more")
    for _ in range(3):
        pg.click("Undo")
    wait_heading(pg, "Step 5 of 6: Link both")
    pg.click("Undo")
    wait_heading(pg, "Step 4 of 6: Add a second node")
    pg.click("Reset")
    wait_heading(pg, "Step 0 (optional): Before you start")
    wait_highlight(pg, "Insert schema reference")


def test_check_marks_show_completed_steps(pg):
    page = pg.page
    assert page.locator(".pl-check").count() == 0
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    page.locator(".pl-check").first.wait_for()
    assert page.locator(".pl-check").count() == 1
    pg.click("Undo")
    end = time.time() + 15
    while page.locator(".pl-check").count() and time.time() < end:
        time.sleep(0.1)
    assert page.locator(".pl-check").count() == 0


def test_snippet_cards_2_and_3_are_inside_the_initial_viewport(pg):
    for title in (CONTEXT_SNIPPET, SCHEMA_SNIPPET):
        box = pg.card(title).bounding_box()
        assert box is not None
        assert box["x"] >= 0 and box["y"] >= 0, box
        assert box["x"] + box["width"] <= 1600 and box["y"] + box["height"] <= 1000, box

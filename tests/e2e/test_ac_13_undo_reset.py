"""AC 13: Undo reverses one step at a time, Reset restores the initial state."""

import time

from conftest import (
    CONTEXT_SNIPPET,
    ORG_INSTANCE,
    ORG_SCHEMA,
    PERSON_INSTANCE,
    PERSON_SCHEMA,
    SCHEMA_SNIPPET,
    YELLOW,
)

EDITORS = (PERSON_INSTANCE, PERSON_SCHEMA, ORG_INSTANCE, ORG_SCHEMA)

# the steps 1 to 5 and the graph size after each of them
STEPS = [
    (lambda pg: pg.click("Insert schema reference"), (2, 1)),
    (lambda pg: pg.copy_insert(SCHEMA_SNIPPET), (2, 1)),
    (lambda pg: pg.copy_insert(CONTEXT_SNIPPET), (2, 1)),
    (lambda pg: pg.click("Add a second node"), (4, 2)),
    (lambda pg: pg.click("Link both"), (4, 3)),
]


def state(pg) -> dict:
    """Graph counts, and for each shown editor its text, color blocks and whether it is expanded.
    The editor of a card that was collapsed again is removed from the page, so such a card is
    expanded for reading and collapsed again (a toggle is not a change for Undo)."""
    editors = {}
    for title in EDITORS:
        if not pg.card_shown(title):
            continue
        expanded = pg.card_expanded(title)
        if not expanded:
            pg.expand(title)
        editors[title] = (pg.text(title), pg.blocks(title), expanded)
        if not expanded:
            pg.collapse(title)
    return {"graph": pg.graph(), "editors": editors}


def wait_state(pg, expected: dict, timeout: float = 15.0) -> None:
    end = time.time() + timeout
    last = None
    while time.time() < end:
        try:
            last = state(pg)
        except Exception as error:  # a card that is being re-rendered
            last = {"error": str(error)}
        if last == expected:
            return
        time.sleep(0.2)
    raise AssertionError(f"state did not match.\nexpected: {expected}\nlast: {last}")


def test_undo_reverses_the_steps_in_reverse_order(pg):
    snapshots = [state(pg)]
    assert not pg.is_enabled("Undo")
    for step, graph in STEPS:
        step(pg)
        pg.expect_graph(*graph)
        pg.settle(1.0)
        snapshots.append(state(pg))
    assert snapshots[-1] != snapshots[0]
    assert pg.is_enabled("Undo")

    for expected in reversed(snapshots[:-1]):
        pg.click("Undo")
        wait_state(pg, expected)
    assert pg.is_enabled("Undo") is False
    wait_state(pg, snapshots[0])  # the initial state


def test_reset_restores_the_initial_state(pg):
    initial = state(pg)
    pg.run_steps(5)
    pg.click_node(YELLOW)  # a selected node: Reset shows the hint again
    assert pg.detail_value("name (schema:name)") == "Alice"
    pg.click("Add more Persons")
    pg.expect_graph(5, 5)
    assert pg.is_enabled("Undo")

    pg.click("Reset")
    # "Add more" collapsed the four boxes: wait until Reset has expanded the Person instance again,
    # so that reading the state does not toggle the card
    pg.card(PERSON_INSTANCE).locator(".monaco-editor").first.wait_for(state="visible")
    wait_state(pg, initial)
    assert not pg.is_enabled("Undo")
    assert not pg.is_enabled("Add more Persons")
    pg.card("Node details").get_by_text("Click a node to show its details.").wait_for()


def test_reset_after_undo_and_graph_edit(pg):
    initial = state(pg)
    pg.run_steps(3)
    pg.click_node(YELLOW)
    pg.card("Node details").get_by_label("name (schema:name)", exact=True).fill("Alicia")
    pg.card("Node details").get_by_role("button", name="Apply", exact=True).click()
    pg.wait_text(PERSON_INSTANCE, lambda t: "name: Alicia" in t)
    pg.click("Undo")
    pg.wait_text(PERSON_INSTANCE, lambda t: "name: Alice\n" in t)
    pg.click("Reset")
    wait_state(pg, initial)
    assert not pg.is_enabled("Undo")

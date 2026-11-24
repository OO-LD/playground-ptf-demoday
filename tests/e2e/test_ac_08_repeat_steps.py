"""AC 8: each step button, clicked a second time, does not change the document."""

from conftest import CONTEXT_SNIPPET, SCHEMA_SNIPPET

# name of the control, how to click it, graph size after the first click
STEPS = [
    ("Insert schema reference", lambda pg: pg.click("Insert schema reference"), (2, 1)),
    ("Insert snippet to schema (JSON Schema)", lambda pg: pg.copy_insert(SCHEMA_SNIPPET), (2, 1)),
    ("Insert snippet to schema (context)", lambda pg: pg.copy_insert(CONTEXT_SNIPPET), (2, 1)),
    ("Add a second node", lambda pg: pg.click("Add a second node"), (4, 2)),
    ("Link both", lambda pg: pg.click("Link both"), (4, 3)),
]


def test_repeated_steps_change_nothing(pg):
    for name, click, graph in STEPS:
        click(pg)
        pg.expect_graph(*graph)
        pg.settle(1.5)
        first = pg.snapshot()
        click(pg)
        pg.settle(1.5)
        second = pg.snapshot()
        assert second == first, f"second click on {name!r} changed the document"

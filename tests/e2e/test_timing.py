"""N-05 (load time) and N-06 (reaction time of step 1)."""

import time

N05_SECONDS = 20.0
N06_SECONDS = 1.0


def test_n05_load_time(pg):
    """From navigation to the ready marker (the page was served from localhost, caches empty)."""
    print(f"\nN-05 load time: {pg.load_seconds:.2f} s")
    assert pg.load_seconds <= N05_SECONDS


def test_n06_step_1_reaction_time(pg):
    """From the click on "Insert schema reference" to the graph line "2 nodes"."""
    button = pg.page.get_by_role("button", name="Insert schema reference", exact=True)
    line = pg.page.get_by_text("Graph: 2 nodes, 1 edges", exact=True)
    start = time.perf_counter()
    button.click()
    line.wait_for(timeout=10_000)
    seconds = time.perf_counter() - start
    print(f"\nN-06 reaction time: {seconds:.3f} s")
    assert seconds <= N06_SECONDS

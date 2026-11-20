"""N-05 (load time) and N-06 (reaction time of step 1 and of a keyboard edit).

The measured values are also written to timing_results.txt (gitignored), so that they can be
reported without `pytest -s`."""

import re
import time
from pathlib import Path

from conftest import CONTEXT_SNIPPET, PERSON_INSTANCE, PERSON_SCHEMA, ROOT

N05_SECONDS = 20.0
N06_SECONDS = 1.0
RESULTS = Path(__file__).with_name("timing_results.txt")


def sync_debounce_seconds() -> float:
    """SYNC_DEBOUNCE_MS of the editor component: the delay before the editor sends an edit."""
    source = (ROOT / "monaco_patch" / "src" / "monacoeditor_component.js").read_text(encoding="utf-8")
    return int(re.search(r"const SYNC_DEBOUNCE_MS = (\d+);", source).group(1)) / 1000


def record(name: str, line: str) -> None:
    """Write the line for the measurement, replacing an older line of the same name."""
    lines = RESULTS.read_text(encoding="utf-8").splitlines() if RESULTS.exists() else []
    lines = [x for x in lines if not x.startswith(f"{name}:")]
    lines.append(f"{name}: {line}")
    RESULTS.write_text("\n".join(sorted(lines)) + "\n", encoding="utf-8")


def test_n05_load_time(pg):
    """From navigation to the ready marker (the page was served from localhost, caches empty)."""
    print(f"\nN-05 load time: {pg.load_seconds:.2f} s")
    record("N-05 load time", f"{pg.load_seconds:.2f} s (limit {N05_SECONDS:.0f} s)")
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
    record("N-06 step 1 reaction time", f"{seconds:.3f} s (limit {N06_SECONDS:.0f} s)")
    assert seconds <= N06_SECONDS


def test_n06_keyboard_edit_reaction_time(pg):
    """From the key press in the `name` line of the Person instance editor to the changed node
    label in the graph data. Limit: 1 s + the debounce of the editor."""
    pg.click("Insert schema reference")
    pg.expect_graph(2, 1)
    pg.copy_insert(CONTEXT_SNIPPET)
    pg.wait_text(PERSON_SCHEMA, lambda t: "@context" in t)
    pg.wait_graph_data(lambda g: any(n["label"] == "Alice" for n in g["nodes"]))

    pg.card(PERSON_INSTANCE).locator(".view-line span", has_text="name").first.click()
    pg.page.keyboard.press("End")
    debounce = sync_debounce_seconds()
    limit = N06_SECONDS + debounce
    start = time.perf_counter()
    pg.page.keyboard.type("x")
    pg.wait_graph_data(lambda g: any(n["label"] == "Alicex" for n in g["nodes"]), timeout=10.0)
    seconds = time.perf_counter() - start
    print(f"\nN-06 keyboard edit reaction time: {seconds:.3f} s (limit {limit:.1f} s)")
    record(
        "N-06 keyboard edit reaction time",
        f"{seconds:.3f} s (limit 1 s + debounce {debounce:.1f} s = {limit:.1f} s)",
    )
    assert seconds <= limit

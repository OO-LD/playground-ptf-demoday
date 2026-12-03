"""Fixtures and helpers of the E2E tests: the built `dist/` is served under a sub-path and opened
in headless Chromium."""

import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build"))
from static_server import StaticServer  # noqa: E402

ACTION_TIMEOUT = 15_000


def summary_text(nodes: int, edges: int) -> str:
    """The graph summary line, with singular and plural."""
    return f"Graph: {nodes} node{'' if nodes == 1 else 's'}, {edges} edge{'' if edges == 1 else 's'}"

READY_TIMEOUT = 60_000
# Known Panel error without visible effect (PLAN section 5)
KNOWN_PAGE_ERRORS = ("e is not a function",)

YELLOW, BLUE, PURPLE, ORANGE = "e6c300", "1f5fd6", "7a5c8c", "f07800"
RED, GREEN = "d00000", "008000"

PERSON_INSTANCE = "Person instance"
PERSON_SCHEMA = "Person schema"
ORG_INSTANCE = "Organisation instance"
ORG_SCHEMA = "Organisation schema"
CONTEXT_SNIPPET = "JSON-LD context snippet"
SCHEMA_SNIPPET = "JSON Schema snippet"
SCHEMA_EDITOR = "Schema editor"
SCHEMA_NODE_TEXT = "Schema nodes can be edited in the schema editor on the right."
INSTANCE_NODE_TEXT = "Instance nodes can only be edited through the form editor to the left."

# Text and color blocks (decorations with class pl-deco-<hex>) of the Monaco model of one editor
_EDITOR_JS = """el => {
  const ed = monaco.editor.getEditors().find(e => e.getContainerDomNode().contains(el));
  const m = ed.getModel();
  const decos = m.getAllDecorations()
    .filter(d => /pl-deco-/.test(d.options.inlineClassName || ''))
    .map(d => ({cls: d.options.inlineClassName, start: d.range.startLineNumber, end: d.range.endLineNumber}));
  return {value: m.getValue(), decos};
}"""

# Centroid of the pixels of the graph canvas that have exactly the given fill color
_PIXELS_JS = """(c, rgb) => {
  const w = c.width, h = c.height;
  const d = c.getContext('2d').getImageData(0, 0, w, h).data;
  let n = 0, sx = 0, sy = 0;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i] === rgb[0] && d[i + 1] === rgb[1] && d[i + 2] === rgb[2] && d[i + 3] > 250) {
      const p = i / 4; sx += p % w; sy += Math.floor(p / w); n++;
    }
  }
  return n ? {x: sx / n, y: sy / n, n, scale: w / c.getBoundingClientRect().width} : null;
}"""

COPY_INSERT = "button:has-text('Insert snippet to schema')"


class Playground:
    """Helpers around one open playground page."""

    def __init__(self, page, load_seconds):
        self.page = page
        self.load_seconds = load_seconds

    # graph

    def graph_line(self) -> str:
        return self.page.get_by_text(re.compile(r"^Graph: \d+ nodes?, \d+ edges?$")).first.inner_text().strip()

    def graph(self) -> tuple[int, int]:
        nodes, edges = re.findall(r"\d+", self.graph_line())
        return int(nodes), int(edges)

    def expect_graph(self, nodes: int, edges: int, timeout: int = ACTION_TIMEOUT) -> None:
        self.page.get_by_text(summary_text(nodes, edges), exact=True).wait_for(timeout=timeout)

    def graph_data(self) -> dict:
        """Nodes (id, label, kind, color) and edges (from, to, label, kind) of the graph, read from
        the hidden element #pl-graph-data of the graph pane."""
        raw = self.page.locator("#pl-graph-data").get_attribute("data-graph")
        return json.loads(raw)

    def wait_graph_data(self, predicate, timeout: float = 15.0) -> dict:
        end = time.time() + timeout
        last: dict = {}
        while time.time() < end:
            try:
                last = self.graph_data()
                if predicate(last):
                    return last
            except Exception:  # the element is being re-rendered
                pass
            time.sleep(0.1)
        raise AssertionError(f"graph data did not match, last: {last}")

    def edges(self, kind: str | None = None) -> list[dict]:
        """Edges of the graph data, sorted, optionally only the ones of the kind."""
        edges = self.graph_data()["edges"]
        return sorted((e for e in edges if kind in (None, e["kind"])), key=lambda e: (e["from"], e["to"], e["label"]))

    def node_center(self, color_hex: str):
        rgb = [int(color_hex[i : i + 2], 16) for i in (0, 2, 4)]
        canvas = self.page.locator(".vis-network canvas").first
        info = canvas.evaluate(_PIXELS_JS, rgb)
        if not info:
            return None
        box = canvas.bounding_box()
        return box["x"] + info["x"] / info["scale"], box["y"] + info["y"] / info["scale"]

    def settled_center(self, color_hex: str) -> tuple[float, float]:
        """Page position of the node with the fill color, after the layout has stopped moving."""
        last = None
        deadline = time.time() + 15
        while time.time() < deadline:
            now = self.node_center(color_hex)
            if now and last and abs(now[0] - last[0]) < 1 and abs(now[1] - last[1]) < 1:
                return now
            last = now
            time.sleep(0.4)
        raise AssertionError(f"node with color {color_hex} not found or still moving")

    def canvas_click(self, point, **kwargs) -> None:
        canvas = self.page.locator(".vis-network canvas").first
        box = canvas.bounding_box()
        canvas.click(position={"x": point[0] - box["x"], "y": point[1] - box["y"]}, **kwargs)

    def click_node(self, color_hex: str) -> None:
        """Click the node with the fill color color_hex, after the layout has stopped moving."""
        self.canvas_click(self.settled_center(color_hex))

    def right_click_node(self, color_hex: str) -> None:
        self.canvas_click(self.settled_center(color_hex), button="right")

    def right_click_edge(self, from_color: str, to_color: str, menu_item: str) -> None:
        """Right-click the edge between two nodes (given by fill color) until its context menu
        shows `menu_item`. The edge is curved, so the points of a grid around the middle between
        the two node centers are tried from the middle outwards."""
        a, b = self.settled_center(from_color), self.settled_center(to_color)
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = max((dx * dx + dy * dy) ** 0.5, 1.0)
        nx, ny = -dy / length, dx / length
        offsets = sorted(range(-96, 97, 6), key=abs)
        item = self.page.get_by_text(menu_item, exact=True)
        for t in (0.5, 0.4, 0.6, 0.3, 0.7):
            for offset in offsets:
                point = (a[0] + dx * t + nx * offset, a[1] + dy * t + ny * offset)
                self.canvas_click(point, button="right")
                try:
                    item.first.wait_for(state="visible", timeout=250)
                    return
                except Exception:
                    pass
        raise AssertionError(f"no context menu with {menu_item!r} found on the edge")

    def context_menu_visible(self) -> bool:
        """True when a context menu of the graph is shown."""
        menu = self.page.locator(".vn-context-menu")
        return menu.count() > 0 and menu.first.is_visible()

    def detail_value(self, label: str) -> str:
        """Value of the field with the label in the node details (a node must be selected)."""
        return self.card("Node details").get_by_label(label, exact=True).input_value()

    # cards and editors

    def card(self, title: str):
        return self.page.locator(".bk-panel-models-layout-Card", has=self.page.get_by_text(title, exact=True)).first

    def card_expanded(self, title: str) -> bool:
        """Expanded when the content of the card (editor or snippet button) is visible."""
        content = self.card(title).locator(f".monaco-editor, {COPY_INSERT}")
        return content.count() > 0 and content.first.is_visible()

    def card_shown(self, title: str) -> bool:
        """The card header is visible."""
        header = self.page.get_by_text(title, exact=True)
        return header.count() > 0 and header.first.is_visible()

    def expand(self, title: str) -> None:
        if not self.card_expanded(title):
            self.page.get_by_text(title, exact=True).first.click()
            self.card(title).locator(f".monaco-editor, {COPY_INSERT}").first.wait_for(state="visible")

    def collapse(self, title: str) -> None:
        if self.card_expanded(title):
            self.page.get_by_text(title, exact=True).first.click()

    def editor(self, title: str) -> dict:
        """Text and color blocks of the card editor, read from the Monaco model (includes lines
        that Monaco does not render because they are scrolled out)."""
        return self.card(title).locator(".monaco-editor").first.evaluate(_EDITOR_JS)

    def text(self, title: str) -> str:
        return self.editor(title)["value"]

    def blocks(self, title: str) -> list[tuple[str, int, int]]:
        """Color blocks as (color hex, start line, end line), sorted by start line."""
        decos = self.editor(title)["decos"]
        return sorted((d["cls"].removeprefix("pl-deco-"), d["start"], d["end"]) for d in decos)

    def validation(self, title: str) -> str:
        """The validation line of the card (SPEC 7.3)."""
        texts = self.card(title).get_by_text(re.compile(r"^(✅|❌|ℹ️)")).all_inner_texts()
        if not texts:
            raise AssertionError(f"no validation line in card {title!r}")
        return texts[-1].strip()

    def wait_validation(self, title: str, pattern: str, timeout: float = 15.0) -> str:
        end = time.time() + timeout
        last = ""
        while time.time() < end:
            try:
                last = self.validation(title)
            except AssertionError as error:
                last = str(error)
            if re.search(pattern, last):
                return last
            time.sleep(0.1)
        raise AssertionError(f"validation line of {title!r} did not match {pattern!r}, last: {last}")

    def wait_text(self, title: str, predicate, timeout: float = 15.0) -> str:
        end = time.time() + timeout
        value = ""
        while time.time() < end:
            value = self.text(title)
            if predicate(value):
                return value
            time.sleep(0.1)
        raise AssertionError(f"text of editor {title!r} did not match, last:\n{value}")

    def click(self, name: str) -> None:
        self.page.get_by_role("button", name=name, exact=True).click()

    def copy_insert(self, snippet_title: str) -> None:
        """Expand the snippet card and click its "Insert snippet to schema" button."""
        self.expand(snippet_title)
        self.card(snippet_title).get_by_role("button", name="Insert snippet to schema").click()

    def is_enabled(self, name: str) -> bool:
        return self.page.get_by_role("button", name=name, exact=True).is_enabled()

    def snapshot(self) -> dict:
        """Text and color blocks of all shown editors, and the graph counts."""
        titles = (PERSON_INSTANCE, PERSON_SCHEMA, ORG_INSTANCE, ORG_SCHEMA)
        return {
            "graph": self.graph(),
            "editors": {t: (self.text(t), self.blocks(t)) for t in titles if self.card_shown(t)},
        }

    def fix_age(self) -> None:
        """Remove the quotes around the age in the Person instance (the exercise of step 2)."""
        self.set_text(PERSON_INSTANCE, self.text(PERSON_INSTANCE).replace("age: '32'", "age: 32"))
        self.wait_text(PERSON_INSTANCE, lambda t: "age: 32" in t)
        self.wait_validation(PERSON_INSTANCE, r"^✅")

    def run_steps(self, upto: int) -> None:
        """Steps 1 to 5 of the walkthrough (SPEC 6; step 6 is the "Add more ..." click), as far as `upto`: 1 schema reference, 2 JSON Schema
        snippet, 3 context snippet, 4 second node, 5 "Link both"."""
        self.click("Insert schema reference")
        self.expect_graph(2, 1)
        if upto >= 2:
            self.copy_insert(SCHEMA_SNIPPET)
            self.wait_text(PERSON_SCHEMA, lambda t: "properties" in t)
            self.fix_age()
        if upto >= 3:
            self.copy_insert(CONTEXT_SNIPPET)
            self.wait_text(PERSON_SCHEMA, lambda t: "@context" in t)
        if upto >= 4:
            self.click("Add a second node")
            self.expect_graph(4, 2)
        if upto >= 5:
            self.click("Link both")
            self.expect_graph(4, 3)
            self.wait_text(PERSON_INSTANCE, lambda t: "works_for" in t)

    def set_text(self, title: str, text: str) -> None:
        """Replace the text of an editor with one edit of its Monaco model (like typing it)."""
        self.card(title).locator(".monaco-editor").first.evaluate(
            """(el, text) => {
              const ed = monaco.editor.getEditors().find(e => e.getContainerDomNode().contains(el));
              ed.executeEdits('e2e', [{range: ed.getModel().getFullModelRange(), text}]);
            }""",
            text,
        )

    def link_select(self, label: str):
        """The select of a link property in the node details (a node must be selected)."""
        return self.card("Node details").get_by_label(label, exact=True)

    def link_options(self, label: str) -> list[str]:
        """Options of the link select with the label in the node details."""
        return self.link_select(label).locator("option").all_inner_texts()

    def wait_link_options(self, label: str, expected: list[str], timeout: float = 15.0) -> None:
        end = time.time() + timeout
        last: list[str] = []
        while time.time() < end:
            try:
                last = self.link_options(label)
            except Exception:  # the form is being re-rendered
                last = []
            if last == expected:
                return
            time.sleep(0.1)
        raise AssertionError(f"options of {label!r} {last} != {expected}")

    def choose_link(self, label: str, option: str) -> None:
        self.link_select(label).select_option(label=option)

    def apply_details(self) -> None:
        self.card("Node details").get_by_role("button", name="Apply", exact=True).click()

    def wait_message_empty(self, timeout: float = 15.0) -> None:
        """Wait until the message line of the graph pane is empty."""
        end = time.time() + timeout
        while time.time() < end:
            if self.message() == "":
                return
            time.sleep(0.1)
        raise AssertionError(f"message line not empty: {self.message()!r}")

    def wait_labels(self, predicate, timeout: float = 15.0) -> list[str]:
        """Wait until the list of node labels of the graph data matches the predicate."""
        data = self.wait_graph_data(lambda g: predicate([n["label"] for n in g["nodes"]]), timeout)
        return [n["label"] for n in data["nodes"]]

    def message(self) -> str:
        """The message line of the graph pane (empty when none)."""
        texts = self.page.get_by_text(re.compile(r"^⚠️")).all_inner_texts()
        return texts[0].strip() if texts else ""

    def wait_snapshot(self, expected: dict, timeout: float = 15.0) -> None:
        end = time.time() + timeout
        last = None
        while time.time() < end:
            try:
                last = self.snapshot()
            except Exception as error:  # a card that is being re-rendered
                last = {"error": str(error)}
            if last == expected:
                return
            time.sleep(0.2)
        raise AssertionError(f"snapshot did not match.\nexpected: {expected}\nlast: {last}")

    def settle(self, seconds: float = 1.0) -> None:
        """Wait for a pending Python round trip. Only for 'nothing changes' checks."""
        time.sleep(seconds)


@pytest.fixture(scope="session")
def dist_server():
    """Serves dist/. With PLAYGROUND_RECORD_VENDOR=<file>, the vendor files that were served during
    the session are written to that file at the end (input of `build.py --keep-list`)."""
    dist = ROOT / "dist"
    assert (dist / "index.html").exists(), "dist/ is not built: uv run python build/build.py --offline"
    with StaticServer(dist) as server:
        yield server
    record = os.environ.get("PLAYGROUND_RECORD_VENDOR")
    if record:
        Path(record).write_text("".join(f"{name}\n" for name in sorted(server.vendor_files)), encoding="utf-8")


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


def open_playground(browser, dist_server, offline: bool = False):
    """Open the playground in a new context and wait for the ready marker. Returns
    (Playground, close), close() closes the context and returns the unexpected page errors. With
    offline=True every request to a host other than localhost is aborted (the aborted URLs are in
    `Playground.blocked`)."""
    context = browser.new_context(viewport={"width": 1600, "height": 1000})
    context.set_default_timeout(ACTION_TIMEOUT)
    blocked: list[str] = []
    if offline:

        def route(r):
            if urlparse(r.request.url).hostname in ("localhost", "127.0.0.1"):
                r.continue_()
            else:
                blocked.append(r.request.url)
                r.abort()

        context.route("**/*", route)
    page = context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(f"{e} | {(e.stack or '')[:700]}"))
    start = time.perf_counter()
    page.goto(dist_server.url + "index.html", timeout=READY_TIMEOUT)
    page.locator('#pl-ready[data-state="ready"]').wait_for(state="attached", timeout=READY_TIMEOUT)
    seconds = time.perf_counter() - start
    page.locator(".monaco-editor").first.wait_for(timeout=ACTION_TIMEOUT)
    playground = Playground(page, seconds)
    playground.blocked = blocked

    def close():
        context.close()
        return [e for e in errors if not any(k in e for k in KNOWN_PAGE_ERRORS)]

    return playground, close


@pytest.fixture
def pg(browser, dist_server):
    """A fresh playground page, loaded and marked ready (hidden element #pl-ready). Page errors
    other than the known Panel error fail the test."""
    playground, close = open_playground(browser, dist_server)
    yield playground
    unexpected = close()
    assert not unexpected, f"page errors: {unexpected}"


@pytest.fixture
def pg_offline(browser, dist_server):
    """Like `pg`, but every request to a host other than localhost is aborted (AC 14)."""
    playground, close = open_playground(browser, dist_server, offline=True)
    yield playground
    unexpected = close()
    assert not unexpected, f"page errors: {unexpected}"

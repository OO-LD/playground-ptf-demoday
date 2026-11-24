"""Smoke test of `panel serve` in headless Chromium (PLAN Task 12).

Run: uv run python tests/e2e/smoke_serve.py
Starts the server, walks through steps 1 to 5 and Undo, checks the node and edge count line of the
side panel after each step, saves screenshots to tests/e2e/smoke_screens/ and checks that the
server output has no Python traceback.
"""

import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SCREENS = Path(__file__).parent / "smoke_screens"
PORT = 5007
URL = f"http://localhost:{PORT}/app"


def wait_for_port(timeout: float = 60) -> None:
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            s.settimeout(0.5)
            if s.connect_ex(("localhost", PORT)) == 0:
                return
        time.sleep(0.5)
    raise RuntimeError("server did not start")


def main() -> int:
    SCREENS.mkdir(exist_ok=True)
    log_path = SCREENS / "server.log"
    errors: list[str] = []
    with open(log_path, "w", encoding="utf-8") as log:
        server = subprocess.Popen(
            [sys.executable, "-m", "panel", "serve", "src/oold_playground/app.py", "--port", str(PORT)],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            wait_for_port()
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width": 1600, "height": 1100})
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("console", lambda m: m.type == "error" and errors.append(f"console: {m.text}"))
                page.goto(URL)

                def expect_graph(text: str) -> None:
                    page.get_by_text(text, exact=True).wait_for(timeout=20000)

                def shot(name: str) -> None:
                    time.sleep(1.5)
                    page.screenshot(path=str(SCREENS / f"{name}.png"), full_page=True)

                def click(name: str) -> None:
                    page.get_by_role("button", name=name, exact=True).click()

                expect_graph("Graph: 1 node, 0 edges")
                page.locator(".monaco-editor").first.wait_for(timeout=20000)
                shot("0-initial")

                click("Insert schema reference")
                expect_graph("Graph: 2 nodes, 1 edge")
                shot("1-schema-reference")

                page.get_by_text("JSON-LD context snippet").click()
                page.locator("button:visible", has_text="Insert snippet to schema").first.click()
                page.get_by_text("JSON-LD context snippet").click()
                time.sleep(1)
                expect_graph("Graph: 2 nodes, 1 edge")
                shot("2-context")

                page.get_by_text("JSON Schema snippet").click()
                page.locator("button:visible", has_text="Insert snippet to schema").first.click()
                page.get_by_text("JSON Schema snippet").click()
                time.sleep(1)
                expect_graph("Graph: 2 nodes, 1 edge")
                shot("3-json-schema")

                click("Add a second node")
                expect_graph("Graph: 4 nodes, 2 edges")
                shot("4-second-node")

                click("Link both")
                expect_graph("Graph: 4 nodes, 3 edges")
                shot("5-link-both")

                click("Undo")
                expect_graph("Graph: 4 nodes, 2 edges")
                shot("6-undo")
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=20)
    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    print("page errors:", errors or "none")
    if "Traceback" in log_text or "Error" in log_text:
        print("SERVER LOG CONTAINS ERRORS:\n" + log_text)
        return 1
    print("smoke test passed; screenshots in", SCREENS)
    return 0


if __name__ == "__main__":
    sys.exit(main())

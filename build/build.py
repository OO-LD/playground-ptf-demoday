"""Build the playground into dist/.

Usage: uv run python build/build.py [--offline] [--keep-list FILE] [--refresh-packages]

1. Builds the Monaco bundle with npm when widgets/src/playground_widgets/monacoeditor_decorated.mjs
   is missing.
2. Builds the wheels of oold-playground and playground-widgets into wheels/.
3. Runs `panel convert --to pyodide-worker` with both wheels into dist/ (app.html, app.js,
   app.resources.zip).
4. With --offline: runs bundle_offline.py on dist/ (service worker, vendor/ copy, index.html).
   The package list build/packages.json is created by a probe when it is missing or when
   --refresh-packages is set. The probe opens the online build in Chromium and logs
   micropip.list() from inside Pyodide. It needs internet access and Playwright.
"""

import argparse
import importlib.metadata
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
WIDGETS = ROOT / "widgets"
MJS = WIDGETS / "src" / "playground_widgets" / "monacoeditor_decorated.mjs"
WHEELS = ROOT / "wheels"
PACKAGES_JSON = BUILD / "packages.json"
PROBE_MARKER = "PACKAGES_JSON "

sys.path.insert(0, str(BUILD))
import bundle_offline  # noqa: E402
import static_server  # noqa: E402


def run(cmd, cwd=ROOT):
    print("$", " ".join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)


def build_monaco_bundle() -> None:
    if MJS.exists():
        return
    npm = shutil.which("npm")
    if npm is None:
        sys.exit("npm not found, but the Monaco bundle is missing")
    patch = ROOT / "monaco_patch"
    run([npm, "ci"], cwd=patch)
    run([npm, "run", "build"], cwd=patch)
    shutil.copyfile(patch / "dist" / "monacoeditor.mjs", MJS)


def build_wheels() -> list[Path]:
    WHEELS.mkdir(exist_ok=True)
    for old in WHEELS.glob("*.whl"):
        old.unlink()
    run(["uv", "build", "--wheel", "-o", WHEELS, "."])
    run(["uv", "build", "--wheel", "-o", WHEELS, "."], cwd=WIDGETS)
    wheels = sorted(WHEELS.glob("*.whl"))
    assert len(wheels) == 2, wheels
    return wheels


def convert(dist: Path, wheels: list[Path]) -> None:
    if dist.exists():
        shutil.rmtree(dist)
    requirements = [
        f"panelini=={importlib.metadata.version('panelini')}",
        "pyyaml",
        "jsonschema",
        "pyld",
        *[w.relative_to(ROOT).as_posix() for w in wheels],
    ]
    run(
        [sys.executable, "-m", "panel", "convert", "src/oold_playground/app.py", "--to", "pyodide-worker",
         "--out", dist, "--requirements", *requirements]
    )
    app_js = (dist / "app.js").read_text(encoding="utf-8")
    for expected in (f"panel-{importlib.metadata.version('panel')}-", f"bokeh-{importlib.metadata.version('bokeh')}-"):
        assert expected in app_js, f"{expected} not in app.js: panel convert uses other versions than .venv"


def probe_packages(dist: Path) -> None:
    """Write build/packages.json: the packages that micropip has installed inside Pyodide."""
    from playwright.sync_api import sync_playwright

    original = (dist / "app.js").read_text(encoding="utf-8")
    hook = (
        'console.log("Environment loaded!");\n'
        f'  console.log("{PROBE_MARKER}" + self.pyodide.runPython('
        '"import json, micropip\\njson.dumps({k: [v.version, v.source] for k, v in micropip.list().items()})"));'
    )
    assert 'console.log("Environment loaded!");' in original
    (dist / "app.js").write_text(original.replace('console.log("Environment loaded!");', hook, 1), encoding="utf-8")
    found: list[str] = []
    try:
        with static_server.StaticServer(dist) as server, sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.on("console", lambda m: found.append(m.text) if m.text.startswith(PROBE_MARKER) else None)
            page.goto(server.url + "app.html")
            for _ in range(240):
                if found:
                    break
                page.wait_for_timeout(500)
            browser.close()
    finally:
        (dist / "app.js").write_text(original, encoding="utf-8")
    if not found:
        sys.exit("package probe: micropip.list() was not logged")
    packages = json.loads(found[0][len(PROBE_MARKER):])
    PACKAGES_JSON.write_text(json.dumps(packages, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {PACKAGES_JSON} ({len(packages)} packages)")


def dir_size(path: Path) -> float:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1e6


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true", help="make dist/ work without internet access")
    ap.add_argument("--keep-list", help="copy only the vendor/ files listed in this file (see bundle_offline.py)")
    ap.add_argument("--refresh-packages", action="store_true", help="run the package probe again")
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    dist = (ROOT / args.out).resolve()

    build_monaco_bundle()
    wheels = build_wheels()
    convert(dist, wheels)
    if args.offline:
        if args.refresh_packages or not PACKAGES_JSON.exists():
            probe_packages(dist)
        bundle_offline.main(dist, PACKAGES_JSON, args.keep_list)
    print(f"dist: {dist} ({dir_size(dist):.1f} MB)")
    for name in ("index.html", "app.html", "sw.js"):
        print(f"  {name}: {'present' if (dist / name).exists() else 'missing'}")


if __name__ == "__main__":
    main()

"""Make a `panel convert --to pyodide-worker` build work without internet access.

Usage: python bundle_offline.py <build_dir> <packages.json>

- Downloads Pyodide core files and the Pyodide packages that the app needs.
- Downloads the PyPI wheels and the Bokeh and Panel wheels into vendor/wheels.
- Copies Panel and Bokeh static files from the local Python environment.
- Writes a service worker (sw.js) that serves CDN URLs from vendor/.
- Writes index.html, which registers the service worker and then opens app.html.
- Rewrites the package installation in app.js to use only local files.

The download step needs internet access. The result does not.
"""

import json
import re
import shutil
import sys
import urllib.request
from pathlib import Path

import bokeh
import panel

PYODIDE_VERSION = "v314.0.7"
PYODIDE_CDN = f"https://cdn.jsdelivr.net/pyodide/{PYODIDE_VERSION}/full/"
PANEL_CDN = f"https://cdn.holoviz.org/panel/{panel.__version__}/dist/"
BOKEH_CDN = "https://cdn.bokeh.org/bokeh/release/"
PYODIDE_CORE = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


def download(url, target):
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    print("download", url)
    with urllib.request.urlopen(url) as r, open(target, "wb") as f:
        shutil.copyfileobj(r, f)


def pypi_wheel_url(name, version):
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json") as r:
        files = json.load(r)["urls"]
    wheels = [f for f in files if f["filename"].endswith("-none-any.whl")]
    if not wheels:
        raise RuntimeError(f"no pure Python wheel for {name}=={version}")
    return wheels[0]["url"], wheels[0]["filename"]


def main(build, packages_file):
    vendor = build / "vendor"
    packages = json.loads(packages_file.read_text())

    # 1. Pyodide core and packages from the Pyodide distribution
    for name in PYODIDE_CORE:
        download(PYODIDE_CDN + name, vendor / "pyodide" / name)
    raw_lock = json.loads((vendor / "pyodide" / "pyodide-lock.json").read_text())["packages"]
    lock = {}
    for key, entry in raw_lock.items():
        for alias in (key, entry.get("name", key)):
            lock[alias.lower()] = lock[alias.lower().replace("_", "-")] = entry
    pyodide_pkgs = [n for n, (_, src) in packages.items() if src == "pyodide"]
    todo, needed = list(pyodide_pkgs), set()
    while todo:
        n = todo.pop().lower()
        if n in needed:
            continue
        needed.add(n)
        todo.extend(lock[n].get("depends", []))
    for n in sorted(needed):
        download(PYODIDE_CDN + lock[n]["file_name"], vendor / "pyodide" / lock[n]["file_name"])

    # 2. Wheels from PyPI and from the Panel CDN
    wheels = []
    for name, (version, src) in packages.items():
        if src == "pypi":
            url, filename = pypi_wheel_url(name, version)
        elif src.startswith("https://"):
            url, filename = src, src.rsplit("/", 1)[1]
        else:
            continue
        download(url, vendor / "wheels" / filename)
        wheels.append(filename)

    # 3. Static files of Panel and Bokeh from the local environment
    shutil.copytree(Path(panel.__file__).parent / "dist", vendor / "panel", dirs_exist_ok=True)
    shutil.copytree(Path(bokeh.__file__).parent / "server" / "static" / "js", vendor / "bokeh", dirs_exist_ok=True)
    # The CDN file names contain the version, the package file names do not.
    for f in list((vendor / "bokeh").glob("bokeh*.min.js")):
        versioned = f.name.replace(".min.js", f"-{bokeh.__version__}.min.js")
        shutil.copy(f, vendor / "bokeh" / versioned)

    # 4. Service worker that maps CDN prefixes to vendor/
    mapping = [
        [PYODIDE_CDN, "vendor/pyodide/"],
        [PANEL_CDN, "vendor/panel/"],
        [BOKEH_CDN, "vendor/bokeh/"],
    ]
    (build / "sw.js").write_text(SW_TEMPLATE.replace("__MAPPING__", json.dumps(mapping)), encoding="utf-8")
    (build / "index.html").write_text(INDEX_HTML, encoding="utf-8")

    # 5. app.js: install from local files only
    app_js = (build / "app.js").read_text(encoding="utf-8")
    if "deps=False" in app_js:
        print("app.js already rewritten")
        return
    local = ", ".join(f"'${{new URL('vendor/wheels/{w}', self.location).href}}'" for w in wheels)
    packed = re.findall(r"'emfs:[^']+'", app_js)
    install = f"await micropip.install([{local}, {', '.join(packed)}], deps=False)"
    app_js, n = re.subn(r"await micropip\.install\(\[[^\]]*\]\)", install, app_js)
    assert n == 1, "micropip.install line not found"
    load = f'await self.pyodide.loadPackage({json.dumps(sorted(needed))});\n  await self.pyodide.loadPackage("micropip");'
    app_js = app_js.replace('await self.pyodide.loadPackage("micropip");', load, 1)
    (build / "app.js").write_text(app_js, encoding="utf-8")

    # 6. app.html: open index.html first when the service worker is not active
    html = (build / "app.html").read_text(encoding="utf-8")
    guard = "<script>if (!navigator.serviceWorker.controller) location.replace('index.html');</script>"
    if guard not in html:
        html = html.replace("<head>", "<head>\n" + guard, 1)
    (build / "app.html").write_text(html, encoding="utf-8")

    size = sum(f.stat().st_size for f in vendor.rglob("*") if f.is_file())
    print(f"pyodide packages: {len(needed)}, wheels: {len(wheels)}, vendor size: {size / 1e6:.1f} MB")


SW_TEMPLATE = """\
// Serves CDN requests from the local vendor/ folder, so the app runs without internet.
const MAPPING = __MAPPING__;
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (event) => {
  const url = event.request.url;
  for (const [prefix, local] of MAPPING) {
    if (url.startsWith(prefix)) {
      const path = url.slice(prefix.length).split("?")[0];
      event.respondWith(fetch(new URL(local + path, self.registration.scope)));
      return;
    }
  }
});
"""

INDEX_HTML = """\
<!doctype html>
<html>
<head><meta charset="utf-8"><title>Loading</title></head>
<body>
<p>Loading...</p>
<script>
navigator.serviceWorker.register("sw.js").then(() => navigator.serviceWorker.ready).then(() => {
  if (navigator.serviceWorker.controller) location.replace("app.html");
  else navigator.serviceWorker.addEventListener("controllerchange", () => location.replace("app.html"));
});
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))

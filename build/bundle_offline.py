"""Make a `panel convert --to pyodide-worker` build work without internet access.

Usage: python bundle_offline.py <build_dir> <packages.json> [--keep-list FILE] [--cache DIR]

- With --keep-list, only the files listed there (paths relative to vendor/, one per line) are
  copied into vendor/. Without it, the full copy is made.
- Downloads are cached in --cache (default: bundle_cache next to this script), so a rebuild
  needs no internet access once the cache is filled.
- The script can run again on the same build directory.

- Downloads Pyodide core files and the Pyodide packages that the app needs.
- Downloads the PyPI wheels and the Bokeh and Panel wheels into vendor/wheels.
- Copies Panel and Bokeh static files from the local Python environment.
- Writes a service worker (sw.js) that serves CDN URLs from vendor/.
- Writes index.html, which registers the service worker and then opens app.html.
- Rewrites the package installation in app.js to use only local files.

The download step needs internet access. The result does not.
"""

import argparse
import json
import re
import shutil
import urllib.request
from pathlib import Path

import bokeh
import panel

PYODIDE_CDN = None  # set in main() from app.js
PANEL_CDN = f"https://cdn.holoviz.org/panel/{panel.__version__}/dist/"
BOKEH_CDN = "https://cdn.bokeh.org/bokeh/release/"
PYODIDE_CORE = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


class Vendor:
    """Places files into vendor/. `keep` is None (all files) or a set of paths relative to vendor/."""

    def __init__(self, vendor, cache, keep):
        self.vendor, self.cache, self.keep = vendor, cache, keep
        self.count = 0

    def wanted(self, rel):
        return self.keep is None or rel in self.keep

    def place_file(self, source, rel):
        if not self.wanted(rel):
            return
        target = self.vendor / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        self.count += 1

    def place_tree(self, source_dir, rel_dir, versioned_copy=None):
        """Copy a directory. `versioned_copy(name)` may return a second file name for a file."""
        for f in sorted(p for p in source_dir.rglob("*") if p.is_file()):
            parent = f.parent.relative_to(source_dir).as_posix()
            base = rel_dir if parent == "." else f"{rel_dir}/{parent}"
            self.place_file(f, f"{base}/{f.name}")
            if versioned_copy and (new := versioned_copy(f.name)):
                self.place_file(f, f"{base}/{new}")

    def fetch(self, url, rel):
        """Path of the cached download. Downloads the file when the cache has no copy."""
        cached = self.cache / rel
        if not cached.exists():
            cached.parent.mkdir(parents=True, exist_ok=True)
            print("download", url)
            with urllib.request.urlopen(url) as r, open(cached, "wb") as f:
                shutil.copyfileobj(r, f)
        return cached

    def place_download(self, url, rel):
        if self.wanted(rel):
            self.place_file(self.fetch(url, rel), rel)


def pypi_wheel_url(name, version, cache):
    """URL and file name of the pure Python wheel. The answer is cached, so a rebuild works offline."""
    cache_file = cache / "pypi_urls.json"
    known = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    key = f"{name}=={version}"
    if key not in known:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json") as r:
            files = json.load(r)["urls"]
        wheels = [f for f in files if f["filename"].endswith("-none-any.whl")]
        if not wheels:
            raise RuntimeError(f"no pure Python wheel for {name}=={version}")
        known[key] = [wheels[0]["url"], wheels[0]["filename"]]
        cache.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(known, indent=1))
    return known[key]


def main(build, packages_file, keep_list=None, cache=None):
    global PYODIDE_CDN
    build = Path(build)
    app_js = (build / "app.js").read_text(encoding="utf-8")
    pyodide_url = re.search(r"https://cdn\.jsdelivr\.net/pyodide/v[\d.]+/full/", app_js)
    assert pyodide_url, "Pyodide CDN URL not found in app.js"
    PYODIDE_CDN = pyodide_url.group(0)

    keep = None
    if keep_list:
        keep = {line.strip() for line in Path(keep_list).read_text().splitlines() if line.strip()}
    cache = Path(cache) if cache else Path(__file__).parent / "bundle_cache"
    vendor_dir = build / "vendor"
    vendor = Vendor(vendor_dir, cache, keep)
    packages = json.loads(Path(packages_file).read_text())

    # 1. Pyodide core and packages from the Pyodide distribution
    for name in PYODIDE_CORE:
        vendor.place_download(PYODIDE_CDN + name, f"pyodide/{name}")
    lock_file = vendor.fetch(PYODIDE_CDN + "pyodide-lock.json", "pyodide/pyodide-lock.json")
    raw_lock = json.loads(lock_file.read_text())["packages"]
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
        vendor.place_download(PYODIDE_CDN + lock[n]["file_name"], f"pyodide/{lock[n]['file_name']}")

    # 2. Wheels from PyPI and from the Panel CDN
    wheels = []
    for name, (version, src) in packages.items():
        if src == "pypi":
            url, filename = pypi_wheel_url(name, version, cache)
        elif src.startswith("https://"):
            url, filename = src, src.rsplit("/", 1)[1]
        else:
            continue
        vendor.place_download(url, f"wheels/{filename}")
        wheels.append(filename)

    # 3. Static files of Panel and Bokeh from the local environment
    vendor.place_tree(Path(panel.__file__).parent / "dist", "panel")
    # The CDN file names contain the version, the package file names do not.
    vendor.place_tree(
        Path(bokeh.__file__).parent / "server" / "static" / "js",
        "bokeh",
        versioned_copy=lambda n: n.replace(".min.js", f"-{bokeh.__version__}.min.js")
        if re.fullmatch(r"bokeh[\w-]*\.min\.js", n)
        else None,
    )

    # 4. Service worker that maps CDN prefixes to vendor/
    mapping = [
        [PYODIDE_CDN, "vendor/pyodide/"],
        [PANEL_CDN, "vendor/panel/"],
        [BOKEH_CDN, "vendor/bokeh/"],
    ]
    (build / "sw.js").write_text(SW_TEMPLATE.replace("__MAPPING__", json.dumps(mapping)), encoding="utf-8")
    (build / "index.html").write_text(INDEX_HTML, encoding="utf-8")

    # 5. app.js: install from local files only (skipped when already done)
    if "deps=False" in app_js:
        print("app.js already rewritten")
    else:
        local = ", ".join(f"'${{new URL('vendor/wheels/{w}', self.location).href}}'" for w in wheels)
        packed = re.findall(r"'emfs:[^']+'", app_js)
        install = f"await micropip.install([{local}, {', '.join(packed)}], deps=False)"
        app_js, n = re.subn(r"await micropip\.install\(\[[^\]]*\]\)", install, app_js)
        assert n == 1, "micropip.install line not found"
        load = f'await self.pyodide.loadPackage({json.dumps(sorted(needed))});\n  await self.pyodide.loadPackage("micropip");'
        assert 'await self.pyodide.loadPackage("micropip");' in app_js, "loadPackage line not found"
        app_js = app_js.replace('await self.pyodide.loadPackage("micropip");', load, 1)
        (build / "app.js").write_text(app_js, encoding="utf-8")

    # 6. app.html: open index.html first when the service worker is not active
    html = (build / "app.html").read_text(encoding="utf-8")
    guard = "<script>if (!(navigator.serviceWorker && navigator.serviceWorker.controller)) location.replace('index.html');</script>"
    if guard not in html:
        html = html.replace("<head>", "<head>\n" + guard, 1)
        (build / "app.html").write_text(html, encoding="utf-8")

    size = sum(f.stat().st_size for f in vendor_dir.rglob("*") if f.is_file())
    print(f"pyodide packages: {len(needed)}, wheels: {len(wheels)}, vendor files: {vendor.count}, "
          f"vendor size: {size / 1e6:.1f} MB")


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
<p id="msg">Loading...</p>
<script>
const msg = document.getElementById("msg");
if (!("serviceWorker" in navigator)) {
  msg.textContent = "This page needs a service worker. Open it through http://localhost "
    + "(for example: uv run python build/static_server.py) or HTTPS, not from the file system.";
} else {
  navigator.serviceWorker.register("sw.js").then(() => navigator.serviceWorker.ready).then(() => {
    if (navigator.serviceWorker.controller) location.replace("app.html");
    else navigator.serviceWorker.addEventListener("controllerchange", () => location.replace("app.html"));
  }).catch((err) => { msg.textContent = "The service worker could not start (" + err.message + "). Open the page "
    + "through http://localhost (for example: uv run python build/static_server.py) or HTTPS, "
    + "not from the file system."; });
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("build_dir")
    ap.add_argument("packages_json")
    ap.add_argument("--keep-list")
    ap.add_argument("--cache")
    args = ap.parse_args()
    main(args.build_dir, args.packages_json, args.keep_list, args.cache)

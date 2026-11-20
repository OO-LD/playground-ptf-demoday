"""Static file server for a built playground, used by build.py (package probe) and the E2E tests.

The files are served under a sub-path (default `/demoday-playground/`), as on GitHub Pages.
The server records every file that it delivers from `<prefix>vendor/` (status 200).
"""

import functools
import http.server
import socket
import threading
import urllib.parse
from pathlib import Path

SUB_PATH = "/demoday-playground/"
MIME = {".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm", ".json": "application/json"}


class _Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **MIME}

    def __init__(self, *args, server_info, **kwargs):
        self.info = server_info
        super().__init__(*args, directory=str(server_info.root), **kwargs)

    def translate_path(self, path):
        clean = path.split("?")[0].split("#")[0]
        if not clean.startswith(self.info.prefix):
            return str(self.info.root / "__outside_prefix__")
        return super().translate_path("/" + clean[len(self.info.prefix) :])

    def send_response(self, code, message=None):
        super().send_response(code, message)
        if code == 200:
            clean = self.path.split("?")[0]
            marker = self.info.prefix + "vendor/"
            if clean.startswith(marker):
                with self.info.lock:
                    self.info.vendor_files.add(urllib.parse.unquote(clean[len(marker) :]))

    def log_message(self, format, *args):
        pass


class StaticServer:
    def __init__(self, root, prefix=SUB_PATH, port=0):
        self.root, self.prefix = Path(root), prefix
        self.vendor_files: set[str] = set()
        self.lock = threading.Lock()
        if port:
            self.port = port
        else:
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                self.port = s.getsockname()[1]
        handler = functools.partial(_Handler, server_info=self)
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", self.port), handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        return f"http://localhost:{self.port}{self.prefix}"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


def main() -> None:
    """Serve dist/ for local use: `uv run python build/static_server.py [--port 8000]`."""
    import argparse
    import time

    ap = argparse.ArgumentParser(description="Serve the built playground on localhost.")
    ap.add_argument("--root", default="dist")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    with StaticServer(args.root, port=args.port) as server:
        print(f"Playground: {server.url}index.html (Ctrl+C to stop)", flush=True)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

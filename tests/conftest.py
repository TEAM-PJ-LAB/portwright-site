"""Shared fixtures: the site served the way GitHub Pages serves it, and a browser.

The server answers /portwright-site/... from the repository root and /live/data/portwright.json from a saved copy
of the file the company site publishes, so the pages are tested under their real paths with nothing from the network.
"""
from __future__ import annotations

import functools
import http.server
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "/portwright-site/"
LIVE = "/live/data/portwright.json"
FIXTURE = Path(__file__).with_name("fixtures") / "portwright-live.json"
PAGES = ["index.html", "progress.html", "ko/index.html", "ko/progress.html"]


class Pages(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # keep test output readable
        pass

    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        if clean == LIVE:
            return str(FIXTURE)
        if clean == PREFIX.rstrip("/"):
            clean = PREFIX
        if clean.startswith(PREFIX):
            return super().translate_path("/" + clean[len(PREFIX):])
        return str(ROOT / "__outside_the_site__")

    def send_error(self, code, message=None, explain=None):
        page = ROOT / "404.html"
        if code == 404 and self.path.startswith(PREFIX) and page.exists():  # what GitHub Pages does
            body = page.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().send_error(code, message, explain)


@pytest.fixture(scope="session")
def origin():
    handler = functools.partial(Pages, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


@pytest.fixture(scope="session")
def base(origin):
    return origin + PREFIX


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    quiet = ["--no-sandbox", "--disable-background-networking", "--disable-sync", "--no-first-run",
             "--disable-component-update"]
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome", args=quiet)
        except Exception:
            b = p.chromium.launch(args=quiet)
        yield b
        b.close()


@pytest.fixture()
def open_page(browser, origin):
    """open_page(path, width=1440, height=900, locale="en-US", js=True, **context) -> page with .problems recorded."""
    contexts = []

    def _open(path: str, width: int = 1440, height: int = 900, locale: str = "en-US", js: bool = True, wait=True, **kw):
        ctx = browser.new_context(viewport={"width": width, "height": height}, locale=locale,
                                  java_script_enabled=js, is_mobile=width < 700, has_touch=width < 700, **kw)
        contexts.append(ctx)
        page = ctx.new_page()
        page.problems = []
        page.requests_made = []
        page.on("console", lambda m: page.problems.append(f"console {m.type}: {m.text}") if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: page.problems.append(f"page error: {e}"))
        page.on("request", lambda r: page.requests_made.append(r.url))
        page.on("requestfailed", lambda r: page.problems.append(f"request failed: {r.url}"))
        page.on("response", lambda r: page.problems.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 and not getattr(page, "expect_404", False) else None)
        page.goto(origin + PREFIX + path, wait_until="networkidle")
        if wait and js:
            page.evaluate("document.fonts.ready")
        return page

    yield _open
    for ctx in contexts:
        ctx.close()

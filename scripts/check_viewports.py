"""Viewport conformance check (ADR-005).

Loads each public page at every viewport in the ADR-005 matrix and fails on:
  * horizontal page overflow (content wider than the viewport)
  * the homepage hero credit/controls overlapping hero text
  * the site-bar brand overlapping its navigation
  * the Andromeda section bar hiding the current page
  * failed same-origin requests or uncaught page errors

Usage (starts its own Flask server on a free port):
    python -m pip install -r requirements-dev.txt
    python -m playwright install chromium
    python scripts/check_viewports.py            # all pages
    python scripts/check_viewports.py / /andromeda/leadership
"""
import socket
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# (label, width, height) — keep in step with docs/responsive-viewport-adr.md.
VIEWPORTS = [
    ("Small phone", 320, 568), ("Android phone", 360, 800), ("iPhone", 393, 852),
    ("Large phone", 430, 932), ("Foldable closed", 344, 882), ("Flip open", 412, 914),
    ("Foldable open", 884, 1104), ("Phone landscape", 844, 390), ("Small phone landscape", 568, 320),
    ("Tablet portrait", 768, 1024), ("Tablet portrait large", 820, 1180), ("Tablet landscape", 1180, 820),
    ("iPad Pro portrait", 1024, 1366), ("iPad Pro landscape", 1366, 1024),
    ("Small laptop", 1280, 720), ("Laptop", 1366, 768), ("Desktop", 1440, 900),
    ("Full HD", 1920, 1080), ("QHD", 2560, 1440), ("Ultrawide", 3440, 1440),
    ("200% zoom", 720, 450),
]

PAGES = ["/", "/voyager", "/voyager/trajectory", "/voyager/plasma", "/voyager/magnetic-field", "/voyager-story",
         "/voyager-light-day", "/near-earth", "/near-earth/orbital-density", "/near-earth/live-orbit",
         "/andromeda", "/andromeda/forecast", "/andromeda/dr4-update", "/andromeda/leadership",
         "/atlas", "/blackhole", "/mars", "/romakon", "/romakon/story", "/field-notes", "/field-notes/better-at-looking", "/field-notes/past-still-changing", "/ai-index", "/architecture"]

PROBE = """() => {
  const R = s => { const e = document.querySelector(s); if (!e) return null;
    const b = e.getBoundingClientRect(); return (b.width && b.height) ? b : null; };
  const hit = (a, b) => a && b && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  const issues = [];
  const overflow = document.documentElement.scrollWidth - innerWidth;
  if (overflow > 0) {
    const culprit = [...document.querySelectorAll('body *')].find(e => e.getBoundingClientRect().right > innerWidth + 1);
    issues.push(`overflows by ${overflow}px` + (culprit ? ` (${culprit.tagName.toLowerCase()}.${culprit.className})` : ''));
  }
  const meta = R('.hero-meta');
  if (['.hero h1', '.hero .lede', '.hero-ctas'].some(s => hit(R(s), meta))) issues.push('hero credit overlaps hero text');
  const nav = document.querySelector('#site-nav');
  if (nav && getComputedStyle(nav).display !== 'none' && hit(R('#site-bar .sb-brand'), R('#site-nav'))) issues.push('brand overlaps navigation');
  const bar = R('#site-bar');
  if (bar && (bar.left > 0.5 || Math.abs(bar.width - document.documentElement.clientWidth) > 1)) issues.push('site bar is not full width');
  for (const sel of ['.andromeda-nav', '.voyager-nav']) {
    const an = document.querySelector(sel);
    if (!an) continue;
    const c = an.querySelector('[aria-current]').getBoundingClientRect(), n = an.getBoundingClientRect();
    if (c.left < n.left - 1 || c.right > n.right + 1) issues.push(`${sel} hides current page`);
  }
  return issues;
}"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main(paths):
    from app import app
    from werkzeug.serving import make_server

    # Layout check only: no live NASA/CelesTrak calls and no rate limiting.
    app.config["RATELIMIT_ENABLED"] = False
    port = free_port()
    server = make_server("127.0.0.1", port, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    failures = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for label, w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            page.route("**/api/**", lambda route: route.fulfill(
                status=503, content_type="application/json", body='{"error": "stubbed for layout check"}'))
            errors = []
            page.on("pageerror", lambda e: errors.append(f"script error: {e}"))
            page.on("requestfailed", lambda r: r.url.startswith(base) and "/api/" not in r.url
                    and "ERR_ABORTED" not in (r.failure or "") and errors.append(f"failed request: {r.url}"))
            for path in paths:
                errors.clear()
                try:
                    page.goto(base + path, wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(250)
                    issues = page.evaluate(PROBE) + errors
                except Exception as exc:  # report and continue with the rest of the matrix
                    issues = [f"could not load: {type(exc).__name__}"]
                for issue in issues:
                    failures += 1
                    print(f"FAIL {label} {w}x{h} {path}: {issue}")
            page.close()
        browser.close()
    server.shutdown()
    checks = len(VIEWPORTS) * len(paths)
    print(f"{checks} page/viewport checks, {failures} issue(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or PAGES))

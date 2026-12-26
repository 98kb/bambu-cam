"""Stills of the website at the width of a phone and of a laptop: the first screen, parts of the
tour, the install part and the end. Less motion is on, so that a still is the same each time.

Needs Google Chrome. Playwright comes from uv.
"""
import functools
import http.server
import os
import re
import sys
import threading
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    os.execvp("uv", ["uv", "run", "--no-project", "--with", "playwright==1.55.0", "python", *sys.argv])

OUT = Path(os.environ["EVIDENCE_OUT"]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
# the headings of the old page and of the new one
PLACES = {"2-details": "Point at it to see|See how far", "3-light": "Switch the chamber light",
          "4-timelapse": "Get a timelapse|A timelapse of each", "5-alerts": "It tells you when", "6-install": "Install it",
          "8-network": "It stays on your own|You need no cloud"}
CENTRE = """heading => {
  const part = heading.closest("section"), r = part.getBoundingClientRect();
  scrollTo({top: r.top + scrollY - Math.max(0, (innerHeight - r.height) / 2), behavior: "instant"});
}"""


class Files(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Files, directory="docs"))
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    for name, width, height in (("phone", 390, 844), ("laptop", 1440, 900)):
        page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")

        def still(place):
            page.wait_for_timeout(500)
            page.screenshot(path=OUT / f"{name}-{place}.png")

        page.goto(f"http://127.0.0.1:{server.server_port}/")
        still("1-first-screen")
        for place, words in PLACES.items():
            heading = page.locator("h2").filter(has_text=re.compile(words))
            if heading.count():
                heading.first.evaluate(CENTRE)
                still(place)
                if place == "3-light":   # the ring on the bulb: with the keyboard focus on the next button, then after a click
                    bulb = page.locator("[data-do=light]")
                    bulb.press("Tab")
                    still("3-light-focus")
                    bulb.click()
                    still("3-light-used")
        page.evaluate('scrollTo({top: 1e6, behavior: "instant"})')
        still("7-end")
    browser.close()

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
          "8-network": "It stays on your own|You need no cloud", "9-agent": "Connect an AI agent"}
CENTRE = """heading => {
  const part = heading.closest(".step, section"), r = part.getBoundingClientRect();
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
        page.evaluate('document.body.dataset.lamp = "off"')  # the header tag with the chamber light off
        still("1-first-screen-light-off")
        page.evaluate('document.body.dataset.lamp = "on"')
        for place, words in PLACES.items():
            heading = page.locator("h2, h3").filter(has_text=re.compile(words))
            if heading.count():
                heading.first.evaluate(CENTRE)
                still(place)
                if place == "3-light":
                    page.locator("[data-do=light]").click()
                    still("3-light-used")
        # the whole agent step, also where it is taller than the screen
        page.locator("#install-agent").screenshot(path=OUT / f"{name}-9-agent-step.png")
        page.evaluate('scrollTo({top: 1e6, behavior: "instant"})')
        still("7-end")
        # with motion: the light in the bulb at the start, the middle and the top of its pulse, close up
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=4)
        page.route(re.compile(r"print\.(webm|mp4)$"), lambda route: route.abort())
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.locator("h2").filter(has_text=PLACES["3-light"]).evaluate(CENTRE)
        page.wait_for_timeout(1000)
        for ms in (0, 250, 500):
            page.evaluate("""ms => { for (const a of document.getAnimations()) if (a.animationName === "lamp") { a.pause(); a.currentTime = ms; } }""", ms)
            page.locator(".tools").screenshot(path=OUT / f"{name}-3-light-pulse-{ms:03}ms.png")
    browser.close()

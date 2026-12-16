#!/usr/bin/env python3
"""Exercise opt-in analytics without sending data to Google."""
import functools
import http.server
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = Path("site").resolve()
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(SITE.parent))) as server:
    # Serve the deployed project prefix just as GitHub Pages does.
    class ProjectHandler(Handler):
        def translate_path(self, path):
            if path.split("?", 1)[0].startswith("/advaita/"):
                path = "/site/" + path[len("/advaita/"):]
            return super().translate_path(path)
    server.RequestHandlerClass = functools.partial(ProjectHandler, directory=str(SITE.parent))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/advaita/"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width":390,"height":844})
        requests = []
        def intercept(route):
            requests.append(route.request.url)
            route.fulfill(status=200, content_type="application/javascript", body="")
        context.route("https://www.googletagmanager.com/**", intercept)
        page = context.new_page()
        # The source uses absolute production URLs for the analytics asset.
        context.route("https://hinduismlibrary.github.io/advaita/assets/js/analytics-consent.js*", lambda route: route.fulfill(status=200, content_type="application/javascript", body=(SITE/"assets/js/analytics-consent.js").read_text()))
        page.goto(base, wait_until="domcontentloaded")
        panel = page.locator("#vd-analytics-panel")
        panel.wait_for(state="visible")
        assert not requests, requests
        panel.get_by_role("button", name="Reject analytics").click()
        page.reload(wait_until="domcontentloaded")
        page.locator("#vd-analytics-settings").wait_for()
        assert not panel.is_visible() and not requests
        page.locator("#vd-analytics-settings").click()
        panel.get_by_role("button", name="Allow analytics").click()
        page.wait_for_function("() => !!document.querySelector('script[src*=\"googletagmanager.com/gtag/js\"]')")
        page.wait_for_timeout(300)
        assert any("G-FH734CL0CY" in url for url in requests), requests
        assert page.evaluate("window['ga-disable-G-FH734CL0CY'] === false")
        page.locator("#vd-analytics-settings").click()
        panel.get_by_role("button", name="Reject analytics").click()
        assert page.evaluate("window['ga-disable-G-FH734CL0CY'] === true")
        count = len(requests)
        page.reload(wait_until="domcontentloaded")
        page.locator("#vd-analytics-settings").wait_for()
        assert len(requests) == count, requests
        browser.close()
    server.shutdown()
print("Analytics opt-in, rejection, persistence and withdrawal passed.")

#!/usr/bin/env python3
"""Exercise article reading, in-flow contents, disclosures, and local search in CI."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import tempfile
import threading

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "article-review-output"
OUT.mkdir(exist_ok=True)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def assert_in_flow_contents(page, slug, width):
    outline = page.locator(".reader-grid > .side-toc, .side-toc").first
    reading = page.locator(".reader-grid > article.article")
    mobile = page.locator("details.mobile-toc").first
    rail = page.locator(".vd-docs-toc-float")
    has_toc = page.locator("#desktop-toc a, .reader-grid > .side-toc a, .side-toc a").count() > 0
    expected_rail = width >= 1366
    page.wait_for_function(
        """expected => {
            const node=document.querySelector('.vd-docs-toc-float');
            if(!node)return !expected;
            const active=node.classList.contains('shown')&&node.getAttribute('aria-hidden')!=='true';
            return active===expected;
        }""",
        arg=expected_rail,
        timeout=10000,
    )
    rail_active = rail.count() > 0 and rail.evaluate(
        "node => node.classList.contains('shown') && node.getAttribute('aria-hidden') !== 'true'"
    )
    assert reading.is_visible(), (slug, width)
    if not has_toc:
        assert not rail_active, (slug, width, "page has no source Contents list")
        return
    if width >= 1366:
        outline_visible = outline.is_visible()
        mobile_visible = mobile.is_visible()
        diagnostic = {
            "rail_is_visible": rail.is_visible() if rail.count() else False,
            "rail_shown": rail.evaluate("node => node.classList.contains('shown')") if rail.count() else False,
            "rail_aria_hidden": rail.get_attribute("aria-hidden") if rail.count() else None,
            "outline_visible": outline_visible,
            "outline_state": outline.evaluate("""node => {
                const s=getComputedStyle(node), b=node.getBoundingClientRect();
                return {className:node.className, display:s.display, visibility:s.visibility,
                    ariaHidden:node.getAttribute('aria-hidden'), width:b.width, height:b.height};
            }""") if outline.count() else {"count": 0},
            "mobile_visible": mobile_visible,
            "mobile_state": mobile.evaluate("""node => {
                const s=getComputedStyle(node), b=node.getBoundingClientRect();
                const summary=node.querySelector('summary'), ss=summary&&getComputedStyle(summary);
                return {className:node.className, display:s.display, visibility:s.visibility,
                    summaryDisplay:ss&&ss.display, summaryVisibility:ss&&ss.visibility,
                    width:b.width, height:b.height};
            }""") if mobile.count() else {"count": 0},
        }
        assert rail_active and not outline_visible and not mobile_visible, (slug, width, diagnostic)
        rail_box = rail.evaluate("""node => {
            const b=node.getBoundingClientRect(), main=document.querySelector('main').getBoundingClientRect();
            const style=getComputedStyle(document.querySelector('main'));
            const contentLeft=main.left+(parseFloat(style.paddingLeft)||0);
            return {left:b.left,right:b.right,width:b.width,gap:contentLeft-b.right};
        }""")
        assert 140 <= rail_box["width"] <= 280 and abs(rail_box["gap"]-24) <= 1, (slug, width, rail_box)
    elif width <= 760:
        assert not rail_active, (slug, width)
        if mobile.is_visible():
            assert not outline.is_visible(), (slug, width)
            assert page.locator("#mobile-toc a").count() > 0, (slug, width)
        else:
            assert outline.is_visible(), (slug, width, "source Contents should remain in flow when no mobile disclosure exists")
    else:
        assert outline.is_visible() and not mobile.is_visible() and not rail_active, (slug, width)


def main():
    articles = json.loads((ROOT / "tools/article-content-audit.json").read_text())
    report = []
    with tempfile.TemporaryDirectory() as directory:
        (Path(directory) / "advaita").symlink_to(ROOT / "site", target_is_directory=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=directory))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/advaita/"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width": 1366, "height": 900})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                for article in articles:
                    slug = article["slug"]
                    response = page.goto(base + "articles/" + slug + "/", wait_until="networkidle")
                    assert response.status == 200, slug
                    assert page.locator("h1").count() == 1, slug
                    assert page.locator("#source-content").is_visible(), slug
                    assert page.locator("#source-content p").count() >= article["paragraphs"], slug
                    assert page.locator("#source-content img").count() >= article["images"], slug
                    anchors = page.locator("#desktop-toc a").evaluate_all("links=>links.map(a=>a.getAttribute('href'))")
                    if anchors:
                        assert all(page.locator(f'[id="{href[1:]}"]').count() == 1 for href in anchors), slug
                        for href in [anchors[0], anchors[len(anchors) // 2], anchors[-1]]:
                            floating_link = page.locator(f'.vd-docs-toc-float a[href="{href}"]')
                            source_link = page.locator(f'#desktop-toc a[href="{href}"]')
                            link = floating_link if floating_link.count() and floating_link.is_visible() else source_link
                            assert link.is_visible(), (slug, href, "Contents link is not visible")
                            link.click()
                            assert page.locator(f'[id="{href[1:]}"]').is_visible(), (slug, href)
                    details = page.locator("#source-content details.sanskrit-reveal").first
                    if details.count():
                        details.locator("summary").click()
                        assert details.get_attribute("open") is not None, slug
                        expect(details.locator("summary")).to_have_text("Hide Sanskrit")
                        details.locator("summary").click()
                        assert details.get_attribute("open") is None, slug
                    for width in (390, 760, 1366):
                        page.set_viewport_size({"width": width, "height": 900})
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (slug, width)
                        assert_in_flow_contents(page, slug, width)
                        if width <= 760 and anchors:
                            mobile_toc = page.locator("details.mobile-toc").first
                            mobile_links = mobile_toc.locator("#mobile-toc a")
                            if mobile_toc.is_visible() and mobile_toc.locator("summary").is_visible() and mobile_links.count():
                                if not mobile_toc.get_attribute("open"):
                                    mobile_toc.locator("summary").click()
                                mobile_link = mobile_links.first
                                assert mobile_link.is_visible(), slug
                                mobile_link.click()
                            else:
                                # Pages without a visible mobile disclosure keep their
                                # source Contents list in flow at this viewport.
                                source_link = page.locator(
                                    "#desktop-toc a:visible, .reader-grid > .side-toc a:visible, .side-toc a:visible"
                                ).first
                                assert source_link.is_visible(), (slug, width, "no visible in-flow Contents link")
                                source_link.click()
                    if slug in {"hinduism-on-women", "a-vaishnava-lens-on-vishnu-as-the-supreme-deity", "on-the-lack-of-steppe-ancestry-and-haplogroups-in-ancient-iranians"}:
                        page.goto(base + "articles/" + slug + "/")
                        page.screenshot(path=str(OUT / (slug + ".png")))
                    report.append({"article": slug, "desktop": "pass", "mobile": "pass", "contents": len(anchors)})
                # Core reading must survive unavailable JavaScript and failed data requests.
                no_js = browser.new_context(java_script_enabled=False, viewport={"width": 390, "height": 844})
                fallback = no_js.new_page()
                for article in articles:
                    fallback.goto(base + "articles/" + article["slug"] + "/")
                    assert fallback.locator("#source-content").is_visible(), article["slug"]
                    assert fallback.locator("#source-content p").count() >= article["paragraphs"], article["slug"]
                    if fallback.locator("#desktop-toc a, .side-toc a").count():
                        assert fallback.locator(".side-toc a, #desktop-toc a").count() > 0, article["slug"]
                no_js.close()
                page.goto(base + "articles/a-vaishnava-lens-on-vishnu-as-the-supreme-deity/")
                page.locator("header.vd-global-header .vd-reader-search-open").click()
                page.get_by_role("searchbox", name="Search the library").fill("Vishnu")
                page.locator(".vd-reader-search-form button[type=submit]").click()
                page.locator("#page-search-results li").first.wait_for(timeout=30000)
                assert "could not be loaded" not in page.locator("#page-search-status").inner_text()
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Passed desktop, mobile, no-JavaScript reading, in-flow contents, and Sanskrit controls for {len(articles)} articles; local search returns results.")


if __name__ == "__main__":
    main()

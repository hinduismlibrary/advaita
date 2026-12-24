#!/usr/bin/env python3
"""Release checks for the documentation redesign on the assembled site."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "visual-smoke-output"
OUT.mkdir(exist_ok=True)
DOCS = [
    "varna-vicara", "practical-guide-to-learning-sanskrit",
    "a-defence-of-the-manusmriti", "a-shashtric-lens-of-varna-part-one",
    "a-vaishnava-lens-on-vishnu-as-the-supreme-deity",
    "a-shaiva-lens-on-shiva-as-the-supreme-deity",
    "meat-eating-in-hinduism-through-the-lens-of-shastra",
    "a-case-for-the-scriptural-validity-of-the-agamas", "hinduism-on-women",
]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

def main():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "advaita").symlink_to(ROOT / "site", target_is_directory=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=tmp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/advaita/"
        report = []
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page(viewport={"width": 1366, "height": 900})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                routes = ["", "pages/purana-library/", "pages/vishnu-purana/",
                          "pages/bhagavatam-with-sridhara-bhasya/", "pages/bhagavad-gita/",
                          "pages/bhavishya-purana/", "pages/bhavishya-purana-brahmaparvan/",
                          "pages/bhavishya-purana-pratisargaparvan/",
                          "pages/bhavishya-purana-brahmaparvan-181-189/",
                          "books/", "books/adi-shankaracharya/", "pages/indology/"]
                home_template_routes = {
                    "pages/purana-library/", "pages/vishnu-purana/",
                    "pages/bhagavatam-with-sridhara-bhasya/", "pages/bhagavad-gita/",
                    "pages/bhavishya-purana/", "pages/bhavishya-purana-brahmaparvan/",
                    "pages/bhavishya-purana-pratisargaparvan/",
                    "pages/bhavishya-purana-brahmaparvan-181-189/",
                    "books/", "books/adi-shankaracharya/",
                }
                routes += ["articles/" + slug + "/" for slug in DOCS]
                for index, route in enumerate(routes):
                    page.set_viewport_size({"width": 1366, "height": 900})
                    response = page.goto(base + route, wait_until="domcontentloaded")
                    assert response and response.ok, route
                    sidebar = page.locator(".vd-docs-sidebar")
                    expected_subjects = ["Defending Dharma", "Scriptures", "Learn Sanskrit", "Advaita Vedānta", "Theology & Scriptural Authority", "Eastern Philosophy", "History & Indology"]
                    if route and route not in home_template_routes:
                        assert sidebar.is_visible(), route
                        assert sidebar.locator('nav[aria-label="Library navigation"]').count() == 1, route
                        assert sidebar.locator("a").count() >= 20, route
                        assert sidebar.locator(".vd-docs-group > summary").all_text_contents() == expected_subjects, route
                    else:
                        assert sidebar.count() == 0, "homepage-template directories should not receive the shared contents sidebar"
                    if not route:
                        home_groups = page.locator(".vd-topic-directory .hp-panel")
                        expected_home_titles = ["Varna and Social Topics", "Other Topics", "Scriptures", "Advaita treatises and stotrams", "Buddhism", "History & Indology"]
                        assert home_groups.count() == len(expected_home_titles)
                        home_titles = home_groups.locator(".hp-section-en").all_text_contents()
                        assert home_titles == expected_home_titles, home_titles
                        home_index = page.locator(".hp-home-index")
                        assert home_index.count() == 0
                        assert page.locator(".hp-home-intro").count() == 0
                        assert page.locator(".hp-home a[href='/advaita/articles/scripture/']").count() == 0
                        assert page.locator(".hp-home a[href='/advaita/pages/indology/']").count() == 0
                        assert page.locator("#buddhism .hp-link-list a").all_text_contents() == ["Mūlamadhyamakakārikā with Candrakīrti"]
                        assert page.locator("#buddhism .hp-link-desc").count() == 0
                        assert page.locator("#buddhism a[href='/advaita/pages/introduction-to-eastern-philosophy/']").count() == 0
                        assert [home_groups.nth(i).locator(".hp-link-list li").count() for i in range(len(expected_home_titles))] == [3, 2, 3, 30, 1, 3]
                        assert home_groups.locator(".hp-subsection-title").count() == 0
                        assert home_groups.locator(".hp-link-desc").count() == 41
                        home_links = page.locator(".hp-home .hp-link-list a").evaluate_all("nodes=>nodes.map(a=>a.getAttribute('href'))")
                        hidden_home_links = {
                            "/advaita/articles/a-defence-of-the-manusmriti/",
                            "/advaita/articles/a-vaishnava-lens-on-vishnu-as-the-supreme-deity/",
                            "/advaita/articles/a-shaiva-lens-on-shiva-as-the-supreme-deity/",
                            "/advaita/pages/vishnu-purana/",
                            "/advaita/pages/introduction-to-hinduism/",
                            "/advaita/articles/a-case-for-the-scriptural-validity-of-the-agamas/",
                            "/advaita/pages/purana-library/",
                        }
                        assert len(home_links) == len(set(home_links)) == 42, home_links
                        assert home_links[0] == "/advaita/articles/varna-vicara/", home_links
                        assert page.locator(".hp-home .hp-link-desc").count() == 41
                        assert not (set(home_links) & hidden_home_links), home_links
                        assert page.locator("#documents").count() == 1
                    if route == "articles/hinduism-on-women/":
                        assert sidebar.locator(".vd-docs-group[open] > summary").all_text_contents() == ["Defending Dharma"]
                    if route and route not in home_template_routes:
                        assert sidebar.bounding_box()["width"] == 236, route
                    else:
                        assert sidebar.count() == 0, route
                    assert page.locator("main").first.is_visible(), route
                    main_x = page.locator("main").first.bounding_box()["x"]
                    assert main_x >= (235 if route and route not in home_template_routes else 0), (route, main_x)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), (route, "desktop overflow")
                    if route.startswith("articles/"):
                        assert page.locator("#source-content").is_visible(), route
                        assert sidebar.locator('a[aria-current="page"]').count() == 1, route
                        outline = page.locator(".reader-grid > .side-toc")
                        reading = page.locator(".reader-grid > article.article")
                        assert outline.is_visible() and reading.is_visible(), route
                        boxes = page.evaluate("""() => {
                            const outline = document.querySelector('.reader-grid > .side-toc');
                            const reading = document.querySelector('.reader-grid > article.article');
                            const left = document.querySelector('.vd-docs-sidebar');
                            const o=outline.getBoundingClientRect(), r=reading.getBoundingClientRect(), l=left.getBoundingClientRect();
                            return {outlineLeft:o.left, outlineRight:o.right, outlineWidth:o.width,
                                readingLeft:r.left, readingRight:r.right, readingWidth:r.width,
                                readingTop:r.top, outlineTop:o.top, libraryRight:l.right,
                                position:getComputedStyle(outline).position,
                                scroll:getComputedStyle(outline).overflowY};
                        }""")
                        assert boxes["libraryRight"] <= boxes["readingLeft"] and boxes["readingRight"] < boxes["outlineLeft"], (route, boxes)
                        assert boxes["readingWidth"] >= 540 and 180 <= boxes["outlineWidth"] <= 225, (route, boxes)
                        assert abs(boxes["readingTop"] - boxes["outlineTop"]) <= 4, (route, boxes)
                        assert boxes["position"] == "sticky" and boxes["scroll"] == "auto", (route, boxes)
                        assert not page.locator("details.mobile-toc").is_visible(), route
                        links = page.locator("#desktop-toc a").evaluate_all("a=>a.map(x=>x.getAttribute('href'))")
                        assert links and all(page.locator(f'[id="{href[1:]}"]').count() == 1 for href in links), route
                        page.locator("#desktop-toc a").first.click()
                        assert page.locator(f'[id="{links[0][1:]}"]').is_visible(), route
                        page.evaluate("window.scrollTo(0,0)")
                        assert page.locator("#source-content .article-cover, #source-content .vishnu-cover-art").count() == 0, route
                        expected = {"articles/hinduism-on-women/":3, "articles/a-vaishnava-lens-on-vishnu-as-the-supreme-deity/":2}
                        assert page.locator("#source-content img").count() == expected.get(route,0), route
                    if route in ("", "articles/hinduism-on-women/", "articles/a-defence-of-the-manusmriti/", "pages/vishnu-purana/"):
                        page.screenshot(path=str(OUT / f"desktop-{index}.png"))
                    if route.startswith("articles/"):
                        page.set_viewport_size({"width":1180,"height":844})
                        assert sidebar.is_visible(), route
                        assert not outline.is_visible() and page.locator("details.mobile-toc").is_visible(), route
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), (route,"narrow laptop overflow")
                    for mobile_width in (320, 390, 430, 768):
                        page.set_viewport_size({"width":mobile_width,"height":844})
                        mobile_bar = page.locator(".vd-mobile-bar")
                        home_mobile_bar = page.locator(".hp-mobile-home-bar")
                        menu = mobile_bar.locator(".vd-mobile-library")
                        mobile_nav = menu.locator(".vd-mobile-nav")
                        home_layout = not route or route in home_template_routes
                        home_header_at_tablet = home_layout and mobile_width > 760
                        if home_header_at_tablet:
                            assert not mobile_bar.is_visible() and not home_mobile_bar.is_visible() and not sidebar.is_visible(), (route, mobile_width)
                            assert page.locator("header.vd-global-header").is_visible(), (route, mobile_width)
                            assert page.locator("header.vd-global-header .hp-library-search input").is_visible(), (route, mobile_width)
                        elif home_layout:
                            assert not mobile_bar.is_visible() and home_mobile_bar.is_visible() and not sidebar.is_visible(), (route, mobile_width)
                            assert home_mobile_bar.locator(".vd-mobile-search").is_visible(), (route, mobile_width)
                        else:
                            assert mobile_bar.is_visible() and not sidebar.is_visible(), (route, mobile_width)
                            assert mobile_bar.locator(".vd-mobile-search").is_visible(), (route, mobile_width)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), (route, mobile_width, "mobile overflow")
                        assert not mobile_nav.is_visible(), (route, mobile_width)
                        if mobile_width == 390 and route and route not in home_template_routes:
                            menu.locator(":scope > summary").click()
                            assert mobile_nav.is_visible(), route
                            assert mobile_nav.locator(".vd-docs-group > summary").all_text_contents() == expected_subjects, route
                            assert set(mobile_nav.locator(".vd-docs-group a").evaluate_all("nodes=>nodes.map(a=>a.getAttribute('href'))")) == set(sidebar.locator(".vd-docs-group a").evaluate_all("nodes=>nodes.map(a=>a.getAttribute('href'))")), route
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), (route, "open mobile menu overflow")
                            menu.locator(":scope > summary").click()
                            assert not mobile_nav.is_visible(), route
                        elif mobile_width == 390:
                            assert not menu.is_visible(), route
                        if route.startswith("articles/"):
                            mobile_outline = page.locator("details.mobile-toc")
                            assert mobile_outline.is_visible() and not outline.is_visible(), (route, mobile_width)
                            if mobile_width == 390:
                                mobile_outline.locator(":scope > summary").click()
                                assert mobile_outline.locator("a").first.is_visible(), route
                                mobile_outline.locator("a").first.click()
                                assert mobile_outline.get_attribute("open") is None, route
                    page.set_viewport_size({"width":390,"height":844})
                    page.evaluate("window.scrollTo(0,0)")
                    if route in ("", "articles/hinduism-on-women/", "pages/vishnu-purana/"):
                        page.screenshot(path=str(OUT / f"mobile-{index}.png"))
                    if route.startswith("articles/"):
                        assert page.locator("details.mobile-toc").is_visible(), route
                        assert page.locator("#source-content").is_visible(), route
                    report.append({"route":route or "/", "desktop":"pass", "mobile":"pass"})
                # Exercise the existing verse controls and search, not their old colour palette.
                page.set_viewport_size({"width":1366,"height":900})
                page.goto(base+"articles/vishnu-purana-book-1-chapter-1/",wait_until="domcontentloaded")
                verse=page.locator(".gita-verse").first
                verse.wait_for(timeout=20000)
                controls=verse.locator(":scope > .gita-controls > details.gita-details")
                assert controls.count()==2
                controls.first.locator("summary").click()
                assert controls.first.get_attribute("open") is not None
                controls.first.locator("summary").click()
                assert controls.first.get_attribute("open") is None
                page.goto(base+"books/adi-shankaracharya/tattvabodha/",wait_until="domcontentloaded")
                reader=page.locator('.shankara-content[data-work="tattvabodha"]')
                reader.locator(".gita-verse").first.wait_for(timeout=20000)
                assert reader.locator(".gita-verse").count()==44
                page.goto(base+"articles/a-vaishnava-lens-on-vishnu-as-the-supreme-deity/")
                page.get_by_role("searchbox",name="Search the library").fill("Vishnu")
                page.get_by_role("button",name="Search",exact=True).click()
                page.locator("#page-search-results li").first.wait_for(timeout=30000)
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    (OUT/"docs-release.json").write_text(json.dumps(report,indent=2))
    print(f"Passed responsive redesign and reader checks for {len(report)} routes.")

if __name__=="__main__":
    main()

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


def assert_in_flow_contents(page, route: str, viewport: int) -> None:
    outline = page.locator(".reader-grid > .side-toc, .side-toc").first
    reading = page.locator(".reader-grid > article.article")
    mobile = page.locator("details.mobile-toc")
    rail = page.locator(".vd-docs-toc-float")
    source_links = page.locator("#desktop-toc a, .reader-grid > .side-toc a, .side-toc a")
    has_toc = source_links.count() > 0
    assert reading.is_visible(), (route, viewport)
    assert page.locator("header.vd-global-header").evaluate("(node)=>getComputedStyle(node).position") == "sticky", (route, viewport)
    assert page.locator("header.vd-global-header .vd-reader-theme-toggle").is_visible(), (route, viewport)
    brand = page.locator("header.vd-global-header .brand").first
    brand_state = page.evaluate("""() => {
        const header=document.querySelector("header.vd-global-header");
        return {count:header?.querySelectorAll(".brand").length||0,candidates:[...(header?.querySelectorAll(".brand")||[])].map(node=>{
            const style=getComputedStyle(node),box=node.getBoundingClientRect();
            return {text:node.innerText.trim(),ariaLabel:node.getAttribute("aria-label"),display:style.display,visibility:style.visibility,opacity:style.opacity,
                width:box.width,height:box.height,parent:node.parentElement?.tagName,parentClasses:node.parentElement?.className};
        })};
    }""")
    assert brand.is_visible() and (brand.inner_text().strip() or brand.get_attribute("aria-label")), (route, viewport, brand_state)
    assert page.locator("header.vd-global-header .vd-reader-search-open").is_visible(), (route, viewport)
    if not has_toc:
        rail_shown = rail.count() > 0 and rail.evaluate("node => node.classList.contains('shown')")
        assert not rail_shown, (route, viewport, "page has no source Contents list")
        page.evaluate("window.scrollTo(0,0)")
        return
    rail.wait_for(state="attached", timeout=20000)
    wide = viewport >= 1366
    if wide:
        page.wait_for_function("() => document.querySelector('.vd-docs-toc-float')?.classList.contains('shown')")
        rail_shown = rail.evaluate("node => node.classList.contains('shown') && node.getAttribute('aria-hidden') !== 'true'")
    else:
        page.wait_for_function("() => { const node=document.querySelector('.vd-docs-toc-float'); return !node || !node.classList.contains('shown'); }")
        rail_shown = rail.evaluate("node => node.classList.contains('shown') && node.getAttribute('aria-hidden') !== 'true'")
    if wide:
        wide_state = page.evaluate("""() => {
            const main=document.querySelector('main'),rail=document.querySelector('.vd-docs-toc-float');
            const outline=document.querySelector('.reader-grid > .side-toc, .side-toc');
            return {mainLeft:main?.getBoundingClientRect().left,mainWidth:main?.getBoundingClientRect().width,
                contentLeft:main?.getBoundingClientRect().left+(parseFloat(getComputedStyle(main).paddingLeft)||0),
                railLeft:rail?.getBoundingClientRect().left,railWidth:rail?.getBoundingClientRect().width,
                shown:rail?.classList.contains('shown'),sourceHidden:outline?getComputedStyle(outline).display==='none':null,
                sourceClass:outline?.className,sourceAriaHidden:outline?.getAttribute('aria-hidden'),sourceInlineDisplay:outline?.style.display};
        }""")
        assert rail_shown and rail.is_visible() and (not outline.count() or not outline.is_visible()), (route, viewport, wide_state)
        rail_box = rail.evaluate("""node => {
            const b=node.getBoundingClientRect(), main=document.querySelector('main').getBoundingClientRect();
            const contentLeft=main.left+(parseFloat(getComputedStyle(document.querySelector('main')).paddingLeft)||0);
            const style=getComputedStyle(node);
            return {position:style.position,width:b.width,gap:contentLeft-b.right,maxHeight:style.maxHeight,
                maxHeightPx:parseFloat(style.maxHeight),viewportHeight:window.innerHeight,
                overflow:style.overflowY,current:node.querySelector('[aria-current="location"]')?.getAttribute('href')||null};
        }""")
        assert rail_box["position"] == "fixed" and 140 <= rail_box["width"] <= 280, (route, viewport, rail_box)
        assert abs(rail_box["gap"]-24) <= 1, (route, viewport, rail_box)
        bounded_height = "100vh" in rail_box["maxHeight"] or (
            rail_box["viewportHeight"] - 64 <= rail_box["maxHeightPx"] <= rail_box["viewportHeight"]
        )
        assert rail_box["overflow"] == "auto" and bounded_height, (route, viewport, rail_box)
        assert rail_box["current"], (route, viewport, rail_box)
    elif viewport <= 760:
        assert not rail_shown, (route, viewport)
        if mobile.is_visible():
            assert not outline.is_visible(), (route, viewport)
            assert page.locator("#mobile-toc a").count() > 0, (route, viewport)
        else:
            assert outline.is_visible(), (route, viewport, "source Contents should remain in flow when no mobile disclosure exists")
    else:
        flow_state = page.evaluate("""() => {
            const outline=document.querySelector('.reader-grid > .side-toc, .side-toc');
            const toc=document.querySelector('#desktop-toc');
            const rail=document.querySelector('.vd-docs-toc-float');
            const describe=node=>node?{tag:node.tagName,id:node.id,className:node.className,inline:node.getAttribute('style'),
                display:getComputedStyle(node).display,visibility:getComputedStyle(node).visibility,opacity:getComputedStyle(node).opacity,
                ariaHidden:node.getAttribute('aria-hidden'),inert:node.inert,rect:(()=>{const r=node.getBoundingClientRect();return{x:r.x,y:r.y,width:r.width,height:r.height}})()}:null;
            return {outline:describe(outline),toc:describe(toc),rail:describe(rail),mobile:describe(document.querySelector('details.mobile-toc'))};
        }""")
        assert outline.is_visible() and not rail_shown and not mobile.is_visible(), (route, viewport, "reader should keep its in-flow Contents", flow_state)
        boxes = page.evaluate("""() => {
            const outline=document.querySelector('.reader-grid > .side-toc, .side-toc');
            const reading=document.querySelector('.reader-grid > article.article');
            const o=outline.getBoundingClientRect(), r=reading.getBoundingClientRect();
            return {outlineLeft:o.left,outlineWidth:o.width,readingLeft:r.left,readingWidth:r.width,
                readingTop:r.top,outlineTop:o.top,position:getComputedStyle(outline).position,
                scroll:getComputedStyle(outline).overflowY};
        }""")
        assert abs(boxes["outlineLeft"]-boxes["readingLeft"]) <= 1, (route, viewport, boxes)
        assert abs(boxes["outlineWidth"]-boxes["readingWidth"]) <= 1, (route, viewport, boxes)
        assert boxes["readingWidth"] >= 280 and boxes["readingTop"] > boxes["outlineTop"], (route, viewport, boxes)
        assert boxes["position"] == "static" and boxes["scroll"] == "visible", (route, viewport, boxes)
    page.evaluate("window.scrollTo(0,0)")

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
                          "pages/advaita-treatises-and-stotrams/",
                          "books/", "books/adi-shankaracharya/", "pages/indology/"]
                # Only the root route keeps homepage behavior; directory pages use the reader shell.
                home_template_routes = set()
                routes += ["articles/" + slug + "/" for slug in DOCS]
                for index, route in enumerate(routes):
                    page.set_viewport_size({"width": 1366, "height": 900})
                    response = page.goto(base + route, wait_until="domcontentloaded")
                    assert response and response.ok, route
                    if route and route not in home_template_routes:
                        page.wait_for_function("""() => {
                            const link = document.querySelector('link[rel~="stylesheet"][href*="docs-design.css"]');
                            return !!(link && link.sheet && link.sheet.cssRules.length);
                        }""", timeout=15000)
                    sidebar = page.locator(".vd-docs-sidebar")
                    assert sidebar.count() == 0, route
                    if not route:
                        home_groups = page.locator(".vd-topic-directory .hp-panel")
                        expected_home_titles = ["Varna and Social Topics", "Other Topics", "Scriptures", "Advaita treatises and stotrams", "Buddhism", "History & Indology"]
                        assert home_groups.count() == 6
                        home_titles = home_groups.locator(".hp-section-en").all_text_contents()
                        assert home_titles == expected_home_titles, home_titles
                        advaita_home_link = page.locator("#advaita .hp-link-list a")
                        assert advaita_home_link.count() == 1
                        assert advaita_home_link.get_attribute("href") == "/advaita/pages/advaita-treatises-and-stotrams/"
                        assert advaita_home_link.inner_text().strip() == "Browse the collection"
                        assert page.locator("#advaita .hp-link-desc").inner_text().strip() == ", with 30 Sanskrit and English treatises and stotrams."
                        home_index = page.locator(".hp-home-index")
                        assert home_index.count() == 0
                        assert page.locator(".hp-home-intro").count() == 0
                        assert page.locator(".hp-home a[href='/advaita/articles/scripture/']").count() == 0
                        assert page.locator(".hp-home a[href='/advaita/pages/indology/']").count() == 0
                        assert page.locator("#buddhism .hp-section-title").count() == 1
                        assert page.locator("#buddhism .hp-section-title").inner_text().strip() == "Buddhism"
                        assert page.locator("#buddhism .hp-link-list li").count() == 1
                        assert page.locator("#buddhism .hp-link-list a").all_text_contents() == ["Mūlamadhyamakakārikā"]
                        assert page.locator("#buddhism .hp-link-desc").count() == 0
                        assert page.locator("#buddhism a[href='/advaita/pages/introduction-to-eastern-philosophy/']").count() == 0
                        assert [home_groups.nth(i).locator(".hp-link-list li").count() for i in range(home_groups.count())] == [3, 2, 3, 1, 1, 3]
                        assert home_groups.locator(".hp-subsection-title").count() == 0
                        assert home_groups.locator(".hp-link-desc").count() == 12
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
                        assert len(home_links) == len(set(home_links)) == 13, home_links
                        assert home_links[0] == "/advaita/articles/varna-vicara/", home_links
                        assert page.locator(".hp-home .hp-link-desc").count() == 12
                        assert not (set(home_links) & hidden_home_links), home_links
                        assert page.locator("#documents").count() == 1
                    if route == "pages/advaita-treatises-and-stotrams/":
                        assert page.get_by_role("heading", name="Advaita treatises and stotrams", level=1).count() == 1
                        assert page.locator("main .hp-link-list a").count() == 30
                    assert page.locator("main").first.is_visible(), route
                    assert page.locator("body.vd-docs-reader").count() == 1, (route, "reader marker missing")
                    if route:
                        assert page.locator("body.home-page, body#home-directory").count() == 0, (route, "non-root page retained homepage hooks")
                    else:
                        assert page.locator("body.home-page#home-directory").count() == 1, (route, "root homepage hooks changed")
                    main_x = page.locator("main").first.bounding_box()["x"]
                    assert main_x < 236, (route, main_x)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), (route, "desktop overflow")
                    if route.startswith("articles/"):
                        assert page.locator("#source-content").is_visible(), route
                        reading = page.locator(".reader-grid > article.article")
                        assert reading.is_visible(), route
                        page.set_viewport_size({"width":1680,"height":900})
                        assert_in_flow_contents(page, route, 1680)
                        page.set_viewport_size({"width":1366,"height":900})
                        assert_in_flow_contents(page, route, 1366)
                        toc_targets = page.evaluate("""() => {
                            const links = [...document.querySelectorAll("#desktop-toc a")].map(link => link.getAttribute("href"));
                            const id_counts = new Map();
                            document.querySelectorAll("[id]").forEach(node => id_counts.set(node.id, (id_counts.get(node.id) || 0) + 1));
                            const invalid = links.filter(href => !href || !href.startsWith("#") || id_counts.get(href.slice(1)) !== 1);
                            return {links, invalid: invalid.slice(0, 20)};
                        }""")
                        links = toc_targets["links"]
                        if links:
                            assert not toc_targets["invalid"], (route, toc_targets)
                            first_href = links[0]
                            floating_link = page.locator(f'.vd-docs-toc-float a[href="{first_href}"]')
                            source_link = page.locator(f'#desktop-toc a[href="{first_href}"]')
                            link = floating_link if floating_link.count() and floating_link.is_visible() else source_link
                            assert link.is_visible(), (route, first_href, "Contents link is not visible")
                            link.click()
                            assert page.locator(f'[id="{first_href[1:]}"]').is_visible(), route
                        page.evaluate("window.scrollTo(0,0)")
                        assert page.locator("#source-content .article-cover, #source-content .vishnu-cover-art").count() == 0, route
                        expected = {"articles/hinduism-on-women/":3, "articles/a-vaishnava-lens-on-vishnu-as-the-supreme-deity/":2}
                        assert page.locator("#source-content img").count() == expected.get(route,0), route
                    if route in ("", "articles/hinduism-on-women/", "articles/a-defence-of-the-manusmriti/", "pages/vishnu-purana/"):
                        page.screenshot(path=str(OUT / f"desktop-{index}.png"))
                    if route.startswith("articles/"):
                        page.set_viewport_size({"width":1180,"height":844})
                        assert sidebar.count() == 0, route
                        assert_in_flow_contents(page, route, 1180)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), (route,"narrow laptop overflow")
                    for mobile_width in (320, 390, 430, 768):
                        page.set_viewport_size({"width":mobile_width,"height":844})
                        mobile_bar = page.locator(".vd-mobile-bar")
                        home_mobile_bar = page.locator(".hp-mobile-home-bar")
                        home_layout = not route
                        home_header_at_tablet = home_layout and mobile_width > 760
                        if home_header_at_tablet:
                            assert not mobile_bar.is_visible() and not home_mobile_bar.is_visible() and sidebar.count() == 0, (route, mobile_width)
                            assert page.locator("header.vd-global-header").is_visible(), (route, mobile_width)
                            assert page.locator("header.vd-global-header .hp-library-search input").is_visible(), (route, mobile_width)
                        elif home_layout:
                            assert not mobile_bar.is_visible() and home_mobile_bar.is_visible() and sidebar.count() == 0, (route, mobile_width)
                            assert home_mobile_bar.locator(".vd-mobile-search").is_visible(), (route, mobile_width)
                        else:
                            assert not mobile_bar.is_visible() and sidebar.count() == 0, (route, mobile_width)
                            assert page.locator("header:visible").count() >= 1, (route, mobile_width)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), (route, mobile_width, "mobile overflow")
                        if route.startswith("articles/"):
                            assert_in_flow_contents(page, route, mobile_width)
                    page.set_viewport_size({"width":390,"height":844})
                    page.evaluate("window.scrollTo(0,0)")
                    if route in ("", "articles/hinduism-on-women/", "pages/vishnu-purana/"):
                        page.screenshot(path=str(OUT / f"mobile-{index}.png"))
                    if route.startswith("articles/"):
                        assert_in_flow_contents(page, route, 390)
                        assert page.locator("#source-content").is_visible(), route
                    report.append({"route":route or "/", "desktop":"pass", "mobile":"pass"})
                # Exercise the largest async Gītā chapter, including its reader styling and mobile layout.
                page.set_viewport_size({"width":1680,"height":900})
                gita_source_requests=[]
                page.on("request",lambda request:gita_source_requests.append(request.url) if "bhagavadgita_chapter_18_slok_" in request.url else None)
                page.goto(base+"articles/bhagavad-gita-chapter-18/",wait_until="domcontentloaded")
                page.wait_for_function("""() => document.querySelectorAll('.gita-verse').length === 78 || document.querySelector('.gita-no-source')""",timeout=30000)
                gita_verses=page.locator(".gita-verse")
                assert gita_verses.count()==78, "Gītā chapter 18 did not render all 78 verses"
                assert page.locator("body.gita-page").count()==1
                assert page.locator(".gita-transliteration-details").count()==78, "Gītā transliteration disclosures are missing"
                assert page.evaluate("""() => performance.getEntriesByType('resource').filter(entry=>entry.name.includes('bhagavadgita_chapter_18_slok_')).length""")==0, "Gītā fetched every verse source before rendering"
                assert not gita_source_requests, "Gītā started per-verse requests before a transliteration was opened"
                lazy_transliteration=page.locator('.gita-transliteration-details[data-transliteration-loaded="false"]').first
                assert lazy_transliteration.count()==1, "Gītā has no lazy transliteration disclosure to exercise"
                lazy_transliteration.locator("summary").click()
                lazy_transliteration.locator(".gita-transliteration em").wait_for(timeout=30000)
                assert lazy_transliteration.locator(".gita-transliteration em").inner_text().strip()
                assert page.locator("main").first.evaluate("node=>node.getBoundingClientRect().width")>=1200, "Gītā reader is still constrained to the narrow article width"
                assert page.locator(".gita-sanskrit").first.evaluate("node=>getComputedStyle(node).textAlign")=="left"
                assert page.locator(".gita-translation").first.evaluate("node=>getComputedStyle(node).textAlign")=="left"
                enhanced_verse=page.locator('.gita-verse[data-sridhara-tools-all="1"]').first
                enhanced_verse.wait_for(timeout=30000)
                assert enhanced_verse.locator(".gita-word-for-word .gita-dual-section").count()==2
                assert enhanced_verse.locator(".gita-commentary-details .gita-reveal p").count()==1
                page.set_viewport_size({"width":390,"height":844})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), "Gītā chapter 18 mobile overflow"
                assert gita_verses.first.is_visible()
                # Confirm the dynamic Bhāgavatam verse keeps its Firehymn stylesheet palette.
                page.set_viewport_size({"width":1366,"height":900})
                page.goto(base+"articles/srimad-bhagavatam-canto-04-chapter-04-sridhara-svami/",wait_until="domcontentloaded")
                bhagavatam_verse=page.locator(".gita-verse").first
                bhagavatam_verse.wait_for(timeout=30000)
                for selector in (".gita-sanskrit", ".gita-translation"):
                    node=bhagavatam_verse.locator(selector)
                    assert node.evaluate("node=>node.style.getPropertyPriority('color')")!="important", "legacy inline palette overrode the Bhāgavatam reader"
                    assert node.evaluate("node=>getComputedStyle(node).color") in ("rgb(22, 23, 26)", "rgb(228, 228, 231)"), "Bhāgavatam verse is outside the reader palette"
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
                page.goto(base+"books/adi-shankaracharya/book-contents.html?work=tattvabodha",wait_until="domcontentloaded")
                complete=page.locator("#sections .chapter-link").first
                complete.wait_for(timeout=20000)
                assert "book-chapter.html" in complete.get_attribute("href") and "full=1" in complete.get_attribute("href")
                complete.click()
                reader=page.locator('.shankara-content[data-work="tattvabodha"]')
                reader.locator(".gita-verse").first.wait_for(timeout=20000)
                assert reader.locator(".gita-verse").count()==44
                page.goto(base+"articles/a-vaishnava-lens-on-vishnu-as-the-supreme-deity/")
                search_trigger=page.locator("header.vd-global-header .vd-reader-search-open")
                search_trigger.wait_for(state="visible",timeout=20000)
                search_trigger.click()
                assert search_trigger.get_attribute("aria-expanded")=="true"
                search_box=page.get_by_role("searchbox",name="Search the library")
                assert search_box.is_visible()
                search_box.fill("Vishnu")
                page.locator("header.vd-global-header .vd-reader-search-form button[type=submit]").click()
                page.locator("#page-search-results li").first.wait_for(timeout=30000)
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    (OUT/"docs-release.json").write_text(json.dumps(report,indent=2))
    print(f"Passed responsive redesign and reader checks for {len(report)} routes.")

if __name__=="__main__":
    main()

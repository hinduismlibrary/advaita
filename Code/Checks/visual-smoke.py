#!/usr/bin/env python3
"""Render representative pages and verify shared layout and disclosure behavior."""
from __future__ import annotations

import json
import re
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
OUT = ROOT / "visual-smoke-output"
OUT.mkdir(exist_ok=True)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def assert_no_visible_devanagari(page) -> None:
    visible_devanagari = page.locator('[lang$="-Deva"], [lang*="-Deva-"], .devanagari-hidden-text').evaluate_all(
        "nodes => nodes.filter(node => node.isConnected && node.getClientRects().length > 0).map(node => ({text:node.textContent.trim(), display:getComputedStyle(node).display}))"
    )
    assert not visible_devanagari, visible_devanagari
    visible_devanagari_text = page.evaluate(r"""() => {
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        const found = [];
        let node;
        while ((node = walker.nextNode())) {
            if (!/[\u0900-\u097f]/.test(node.nodeValue || "")) continue;
            const parent = node.parentElement;
            if (!parent || parent.closest("script,style,noscript,template,textarea,[hidden]")) continue;
            const range = document.createRange();
            range.selectNodeContents(node);
            if (range.getClientRects().length && getComputedStyle(parent).visibility !== "hidden") {
                found.push(node.nodeValue.trim());
            }
        }
        return found.slice(0, 30);
    }""")
    assert not visible_devanagari_text, visible_devanagari_text


def assert_site_palette(page) -> None:
    colors = page.locator("a").evaluate_all(
        "links => links.filter(link => !link.closest('.hp-section-title,.vd-docs-sidebar') && !link.classList.contains('brand')).map(link => getComputedStyle(link).color)"
    )
    assert all(color in ("rgb(47, 91, 211)", "rgb(138, 169, 255)") for color in colors), colors
    background = page.locator("body").evaluate(
        "element => getComputedStyle(element).backgroundColor"
    )
    assert background in ("rgb(255, 255, 255)", "rgb(17, 18, 20)"), background
    assert_no_visible_devanagari(page)
    blue_labels = page.locator(
        ".vd-label-en, .vd-label-iast, .label-en, .original-work-iast, "
        ".ad-entry-original-iast, .catalog-iast, .chapter-iast, "
        ".purana-name-iast, "
        ".hp-home-title-iast, .hp-link-en, .hp-original-iast"
    ).evaluate_all("nodes => nodes.map(node => getComputedStyle(node).color)")
    assert all(color in ("rgb(22, 23, 26)", "rgb(228, 228, 231)", "rgb(100, 102, 109)", "rgb(154, 155, 161)", "rgb(47, 91, 211)", "rgb(138, 169, 255)") for color in blue_labels), blue_labels


def run() -> None:
    with tempfile.TemporaryDirectory() as directory:
        public = Path(directory)
        (public / "advaita").symlink_to(SITE, target_is_directory=True)
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(QuietHandler, directory=str(public))
        )
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/advaita/"
        report = {}
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1366, "height": 900})
                page.emulate_media(color_scheme="dark")
                browser_errors = []
                javascript_errors = []
                page.on("console", lambda message: browser_errors.append(message.text) if message.type == "error" else None)
                page.on("pageerror", lambda error: javascript_errors.append(str(error)))
                page.goto(base, wait_until="domcontentloaded")
                page.wait_for_function("""() => {
                    const link = document.querySelector('link[rel="stylesheet"][href*="home-library.css"]');
                    return Boolean(link?.sheet && link.sheet.cssRules.length > 0);
                }""", timeout=20000)
                assert "___MASK_" not in page.content() and "</script>___" not in page.content(), "Homepage contains mask artifacts"
                assert "Vivekadrishti" in page.title(), page.title()
                assert page.locator(".hp-home-title-iast").count() == 0
                assert page.locator(".hp-home-title").inner_text().strip() == "Library"
                assert page.locator(".hp-home-intro, .hp-home-index").count() == 0
                assert page.locator(".site-footer").count() == 0
                home_text = page.locator(".hp-home").inner_text().lower()
                for note in ("reference library for hindu scripture", "verification in progress", "pinned source mirror", "audit log", "translation review is ongoing"):
                    assert note not in home_text, note
                assert page.locator("a[href='/advaita/pages/introduction-to-hinduism/']").count() == 0
                assert page.locator("a[href='/advaita/articles/a-case-for-the-scriptural-validity-of-the-agamas/']").count() == 0
                assert page.locator("a[href='/advaita/articles/a-shaiva-lens-on-shiva-as-the-supreme-deity/']").count() == 0
                assert page.locator("a[href='/advaita/articles/a-vaishnava-lens-on-vishnu-as-the-supreme-deity/']").count() == 0
                assert page.locator("a[href='/advaita/articles/a-defence-of-the-manusmriti/']").count() == 0
                page.evaluate("() => document.fonts.ready")
                home_style = page.evaluate("""() => {
                    const body = getComputedStyle(document.body);
                    const link = getComputedStyle(document.querySelector('#dharma .hp-link-list a'));
                    return {font: body.fontFamily, background: body.backgroundColor,
                        foreground: body.color, accent: link.color,
                        mainBackground: getComputedStyle(document.querySelector('.hp-home')).backgroundColor};
                }""")
                assert "system-ui" in home_style["font"], home_style
                assert home_style["background"] in ("rgb(255, 255, 255)", "rgb(17, 18, 20)"), home_style
                assert home_style["mainBackground"] == home_style["background"], home_style
                assert home_style["foreground"] in ("rgb(22, 23, 26)", "rgb(228, 228, 231)"), home_style
                assert home_style["accent"] in ("rgb(47, 91, 211)", "rgb(138, 169, 255)"), home_style
                header = page.locator("body > header.vd-global-header")
                assert header.count() == 1 and header.is_visible(), "Homepage header is missing"
                assert page.locator(".vd-docs-sidebar:visible, .side-toc:visible, [data-page-toc]:visible").count() == 0, "Homepage contents sidebar should be absent"
                assert header.locator(".vd-search-form:visible").count() == 1, "Homepage search is missing"
                panels = page.locator(".vd-topic-directory .hp-column > .hp-panel")
                assert panels.count() == 6
                expected_subjects = {"Varna and Social Topics", "Other Topics", "Scriptures", "Advaita treatises and stotrams", "Buddhism", "History & Indology"}
                assert set(panels.locator(".hp-section-en").all_text_contents()) == expected_subjects
                advaita_home_link = page.locator("#advaita .hp-link-list a")
                assert advaita_home_link.count() == 1
                assert advaita_home_link.get_attribute("href") == "/advaita/books/adi-shankaracharya/"
                assert advaita_home_link.inner_text().strip() == "Browse the collection"
                assert page.locator("#advaita .hp-link-desc").inner_text().strip() == ", with 30 Sanskrit and English treatises and stotrams."
                assert page.locator(".hp-home a[href='/advaita/articles/scripture/']").count() == 0
                assert page.locator(".hp-home a[href='/advaita/pages/indology/']").count() == 0
                assert page.locator(".hp-home a[href='/advaita/pages/introduction-to-eastern-philosophy/']").count() == 0
                assert page.locator("#buddhism .hp-link-list a").all_text_contents() == ["Mūlamadhyamakakārikā"]
                assert page.locator("#buddhism .hp-link-desc").count() == 0
                assert page.locator(".hp-link-list a").count() == 13
                assert page.locator(".hp-link-desc").count() == 12
                assert panels.locator(".hp-link-list a").count() == 13
                assert panels.locator(".hp-link-list a").evaluate_all("nodes => nodes.every(a => a.closest('#buddhism') ? !a.nextElementSibling?.classList.contains('hp-link-desc') : a.nextElementSibling?.classList.contains('hp-link-desc'))")
                assert page.locator("#dharma a[href='/advaita/articles/hinduism-on-women/']").count() == 1
                assert page.locator("#dharma a[href='/advaita/articles/varna-vicara/']").count() == 1
                assert page.locator("#other-topics a[href='/advaita/articles/meat-eating-in-hinduism-through-the-lens-of-shastra/']").count() == 1
                assert page.locator("#other-topics a[href='/advaita/articles/practical-guide-to-learning-sanskrit/']").count() == 1
                assert page.locator("#shastras a").count() == 3
                report["home"] = {"categories": 6, "documents": 13, "scripture_index": "hidden", "contents_sidebar": "absent", "search_visible": True}
                page.screenshot(path=str(OUT / "home.png"))
                page.set_viewport_size({"width": 390, "height": 844})
                page.reload(wait_until="domcontentloaded")
                page.wait_for_function("""() => {
                    const link = document.querySelector('link[rel="stylesheet"][href*="home-library.css"]');
                    return Boolean(link?.sheet && link.sheet.cssRules.length > 0);
                }""", timeout=20000)
                assert page.locator(".hp-mobile-home-bar").is_visible(), "Mobile homepage bar is hidden"
                assert page.locator(".hp-mobile-home-bar .vd-mobile-brand").inner_text().strip() == "Vivekadrishti"
                assert page.locator(".hp-mobile-home-bar .vd-mobile-search").is_visible(), "Mobile search link is hidden"
                assert page.locator("body > header.vd-global-header:visible").count() == 0, "Desktop header should be hidden on mobile"
                assert page.locator(".vd-docs-sidebar:visible, .side-toc:visible, [data-page-toc]:visible").count() == 0
                report["home_mobile"] = {"brand": "visible", "search": "visible", "contents_sidebar": "absent"}
                page.emulate_media(color_scheme="light")

                page.set_viewport_size({"width": 1366, "height": 900})
                page.goto(base + "articles/a-defence-of-the-manusmriti/", wait_until="domcontentloaded")
                page.locator(".article-head h1").wait_for(timeout=20000)
                assert "Manusm" in page.locator(".article-head h1").inner_text()
                assert page.locator("#desktop-toc a").count() >= 5
                assert page.locator("#source-content p").count() >= 147
                sanskrit = page.locator("#source-content p.manu-original-sanskrit")
                assert sanskrit.count() >= 20, f"Expected separate Devanagari blocks, found {sanskrit.count()}"
                sanskrit_metrics = sanskrit.evaluate_all("""nodes => nodes.map(node => ({
                    lang: node.getAttribute("lang"),
                    display: getComputedStyle(node).display
                }))""")
                assert all(
                    row["lang"] == "sa-Deva" and row["display"] == "block"
                    for row in sanskrit_metrics
                ), sanskrit_metrics
                article_text = page.locator("#source-content").inner_text()
                for note in (
                    "Closing colophon in the paper",
                    "original paper scan, PDF",
                    "source locator not supplied in the paper",
                ):
                    assert note not in article_text, note
                assert page.locator('#source-content .article-cover, #source-content img[src$="om-emblem.webp"]').count() == 0
                page.screenshot(path=str(OUT / "manusmriti.png"))
                contents = page.locator('#desktop-toc a[href="#women"]')
                contents.click()
                assert page.locator("#source-content #women").is_visible()
                quote_style = page.locator("#source-content .scripture-quote-pair > p.translation").first.evaluate("el => ({size:getComputedStyle(el).fontSize, weight:getComputedStyle(el).fontWeight, rail:getComputedStyle(el).borderLeftWidth, family:getComputedStyle(el).fontFamily})")
                assert quote_style["size"] == "15px" and quote_style["weight"] == "700" and quote_style["rail"] == "3px" and "system-ui" in quote_style["family"], quote_style
                report["manusmriti"] = {"contents": "working", "sanskrit_blocks": len(sanskrit_metrics), "cover": "removed"}
                page.goto(base + "books/adi-shankaracharya/", wait_until="domcontentloaded")
                page.wait_for_function("document.querySelectorAll('#advaita-texts .hp-link-list a').length === 30", timeout=20000)
                advaita_links = page.locator("#advaita-texts .hp-link-list a")
                assert advaita_links.count() == 30
                assert advaita_links.first.inner_text() == "Advaitamakaranda"
                assert page.locator("#stotrams a").inner_text() == "Advaitapañcaratnam"
                assert page.locator("#advaita-texts .hp-section-title").count() == 0
                assert page.locator("#text-editions").count() == 0
                advaita_hrefs = advaita_links.evaluate_all("nodes => nodes.map(a => a.getAttribute('href'))")
                assert len(advaita_hrefs) == 30 and len(set(advaita_hrefs)) == 30
                assert all(href.startswith("/advaita/books/adi-shankaracharya/book-contents.html?work=") for href in advaita_hrefs), advaita_hrefs
                assert all("full=" not in href for href in advaita_hrefs), advaita_hrefs
                assert page.locator(".vd-docs-sidebar:visible, .side-toc:visible, [data-page-toc]:visible").count() == 0
                page.evaluate("() => document.fonts.ready")
                assert "system-ui" in page.locator("body").evaluate("(el)=>getComputedStyle(el).fontFamily")
                assert page.locator("body").evaluate("(el)=>getComputedStyle(el).backgroundColor") in ("rgb(255, 255, 255)", "rgb(17, 18, 20)")
                advaita_link_color = advaita_links.first.evaluate("(el)=>getComputedStyle(el).color")
                assert advaita_link_color in ("rgb(47, 91, 211)", "rgb(138, 169, 255)"), advaita_link_color
                report["directory"] = {"entries_checked": advaita_links.count(), "layout": "dedicated homepage-style list", "palette": "Firehymn blue links and theme"}
                page.screenshot(path=str(OUT / "advaita-directory.png"))

                page.goto(base + "pages/purana-library/", wait_until="domcontentloaded")
                purana_links = page.locator(".hp-directory .hp-link-list a")
                assert purana_links.count() == 5
                assert purana_links.all_text_contents()[:3] == ["Bhaviṣya Purāṇa", "Viṣṇu Purāṇa", "Śrīmad-Bhāgavata Purāṇa"]
                assert page.locator("a[href='/advaita/articles/scripture/']").count() == 0
                page.evaluate("() => document.fonts.ready")
                assert "system-ui" in page.locator("body").evaluate("(el)=>getComputedStyle(el).fontFamily")
                assert page.locator(".hp-link-list a").first.evaluate("(el)=>getComputedStyle(el).color") in ("rgb(47, 91, 211)", "rgb(138, 169, 255)")
                assert page.locator(".vd-docs-sidebar:visible, .side-toc:visible, [data-page-toc]:visible").count() == 0
                report["puranas"] = {"entries_checked": purana_links.count(), "layout": "homepage list", "general_scripture_index": "hidden"}
                page.screenshot(path=str(OUT / "purana-library.png"))

                page.goto(base + "articles/puranic-chronology/", wait_until="domcontentloaded")
                tool_brand = page.locator(".sitebar .brand")
                tool_brand_metrics = tool_brand.evaluate("""node => {
                    const devanagari = node.querySelector('[lang$="-Deva"]');
                    return {before:getComputedStyle(node,"::before").content,
                        devanagari:Boolean(devanagari),
                        devanagariDisplay:devanagari ? getComputedStyle(devanagari).display : null};
                }""")
                assert tool_brand_metrics == {"before": '"Vivekadrishti"', "devanagari": True, "devanagariDisplay": "none"}, tool_brand_metrics
                assert_no_visible_devanagari(page)
                report["article_tool_brand"] = "Latin Vivekadrishti; Devanagari hidden"

                page.goto(base + "pages/bhagavatam-with-sridhara-bhasya/", wait_until="domcontentloaded")
                canto_links = page.locator("#cantos .hp-link-list a")
                assert canto_links.count() == 12
                assert canto_links.first.inner_text() == "Canto 1" and canto_links.last.inner_text() == "Canto 12"
                assert canto_links.nth(3).evaluate("(el)=>el.nextElementSibling.innerText") == ", 31 chapters."
                assert page.locator(".vd-docs-sidebar:visible, .side-toc:visible, [data-page-toc]:visible").count() == 0
                page.goto(base + "articles/srimad-bhagavatam-canto-01-sridhara-svami/", wait_until="domcontentloaded")
                page.locator("#canto-1 .hp-link-list a").first.wait_for(timeout=20000)
                canto_chapters = page.locator("#canto-1 .hp-link-list a")
                assert canto_chapters.count() == 19
                assert canto_chapters.first.inner_text() == "Chapter 1"
                assert "Questions by the Sages" in canto_chapters.first.evaluate("(el)=>el.nextElementSibling.innerText")
                assert canto_chapters.first.get_attribute("href") == "/advaita/articles/srimad-bhagavatam-canto-01-chapter-01-sridhara-svami/"
                page.goto(base + "articles/srimad-bhagavatam-canto-01-chapter-01-sridhara-svami/", wait_until="domcontentloaded")
                assert page.locator(".source-note").count() == 0
                assert "Coverage runs through" not in page.locator("body").inner_text()

                page.goto(base, wait_until="domcontentloaded")
                bhavishya_home_link = page.locator('#shastras a[href="/advaita/pages/bhavishya-purana/"]')
                assert bhavishya_home_link.count() == 1
                bhavishya_home_link.click()
                expect(page.locator("#brahmaparvan")).to_be_visible()
                assert "Madhyamaparvan and Uttaraparvan" in page.locator("#availability").inner_text()
                page.goto(base + "pages/bhavishya-purana/", wait_until="domcontentloaded")
                assert page.locator("#brahmaparvan .hp-link-list a").count() == 216
                assert sum([7, 35, 32, 19]) == page.locator("#part-1 .hp-link-list a, #part-2 .hp-link-list a, #part-3 .hp-link-list a, #part-4 .hp-link-list a").count()
                page.goto(base + "pages/bhavishya-purana-pratisargaparvan/", wait_until="domcontentloaded")
                pratisarga_links = page.locator(".hp-directory .hp-link-list a")
                assert pratisarga_links.count() == 93
                assert page.locator("#part-1 .hp-link-list a").count() == 7
                page.goto(base + "pages/bhavishya-purana-brahmaparvan/", wait_until="domcontentloaded")
                brahma_links = page.locator("#brahmaparvan .hp-link-list a")
                assert brahma_links.count() == 216
                assert brahma_links.first.inner_text() == "Chapter 1.1"
                assert "Śatānīka’s Inquiry" in brahma_links.first.evaluate("(el)=>el.nextElementSibling.innerText")
                page.goto(base + "pages/bhavishya-purana-brahmaparvan-181-189/", wait_until="domcontentloaded")
                assert page.locator("#chapters .hp-link-list a").count() == 9
                assert "Context block surrounding Chapter 184." in page.locator("#chapters").inner_text()

                page.goto(base + "pages/vishnu-purana/", wait_until="domcontentloaded")
                vishnu_links = page.locator(".hp-directory .hp-link-list a")
                assert vishnu_links.count() == 126
                assert page.locator("#book-1 .hp-link-list a").first.inner_text() == "Chapter 1"
                assert "Maitreya’s Questions to Parāśara" in page.locator("#book-1 .hp-link-list a").first.evaluate("(el)=>el.nextElementSibling.innerText")
                report["purana_indexes"] = {"bhagavatam_cantos": 12, "bhagavatam_canto_1_chapters": 19, "bhavishya_brahmaparvan": 216, "bhavishya_pratisargaparvan": 93, "vishnu_purana": 126}

                page.goto(base + "articles/varna-vicara/", wait_until="domcontentloaded")
                quote_pairs = page.locator(".scripture-quote-pair")
                quote_pairs.first.wait_for(timeout=20000)
                rail_metrics = quote_pairs.evaluate_all("""
                    pairs => pairs.map(pair => {
                        const source = pair.querySelector('.revealed-sanskrit [lang^="sa-Deva"], p[lang^="sa-Deva"]');
                        const translations = Array.from(pair.querySelectorAll(':scope > p.translation'));
                        const styles = translations.map(node => getComputedStyle(node));
                        const boxes = translations.map(node => node.getBoundingClientRect());
                        return {
                            sourcePresent: Boolean(source),
                            sourceDisplay: source ? getComputedStyle(source).display : null,
                            sourceVisible: source ? source.getClientRects().length > 0 : false,
                            translationCount: translations.length,
                            translationsVisible: translations.length > 0 && translations.every(node => getComputedStyle(node).display !== 'none'),
                            railWidths: styles.map(style => style.borderLeftWidth),
                            railColors: styles.map(style => style.borderLeftColor),
                            bottomMargins: styles.map(style => style.marginBottom),
                            gaps: boxes.slice(0, -1).map((box, index) => boxes[index + 1].top - box.bottom)
                        };
                    })
                """)
                # Fifteen bilingual source groups and two English-only repeated maxims.
                assert len(rail_metrics) == 17, f"Expected 17 Varṇa quote groups, got {len(rail_metrics)}"
                assert sum(row["sourcePresent"] for row in rail_metrics) == 15, rail_metrics
                sanskrit_sources = page.locator("#source-content .scripture-quote-pair [lang='sa-Deva']")
                assert sanskrit_sources.count() == 15
                assert sanskrit_sources.evaluate_all("nodes => nodes.every(node => !/[०-९]/.test(node.textContent))"), "Displayed Sanskrit contains verse or footnote numbers"

                assert all(row["translationCount"] == 1 for row in rail_metrics), rail_metrics
                typography = page.evaluate("""
                    () => {
                        const content = document.querySelector('#source-content');
                        const prose = content.querySelector('.document-section > p:not(.reference)');
                        const quote = content.querySelector('.scripture-quote-pair');
                        const translation = quote.querySelector('p.translation');
                        const source = quote.querySelector('[lang="sa-Deva"]');
                        const main = document.querySelector('main#main-content');
                        return {
                            proseWidth: prose.getBoundingClientRect().width,
                            quoteWidth: quote.getBoundingClientRect().width,
                            proseWeight: getComputedStyle(prose).fontWeight,
                            proseSize: getComputedStyle(prose).fontSize,
                            translationWeight: getComputedStyle(translation).fontWeight,
                            translationSize: getComputedStyle(translation).fontSize,
                            translationColor: getComputedStyle(translation).color,
                            sourceWeight: getComputedStyle(source).fontWeight,
                            sourceSize: getComputedStyle(source).fontSize,
                            sourceColor: getComputedStyle(source).color,
                            tocSize: getComputedStyle(document.querySelector(".side-toc .toc a")).fontSize,
                            tocTitleSize: getComputedStyle(document.querySelector(".side-toc .side-toc-title")).fontSize,
                            outerColor: getComputedStyle(document.body).backgroundColor,
                            paperColor: getComputedStyle(main).backgroundColor
                        };
                    }
                """)
                assert abs(typography["proseWidth"] - typography["quoteWidth"]) < 1, typography
                assert typography["proseWeight"] == "400", typography
                prose_style = page.locator("#source-content .document-section > p:not(.reference)").first.evaluate("node => ({family: getComputedStyle(node).fontFamily, color: getComputedStyle(node).color, hyphens: getComputedStyle(node).hyphens, size: getComputedStyle(node).fontSize})")
                assert "system-ui" in prose_style["family"] and prose_style["hyphens"] == "none" and prose_style["size"] == "15px", prose_style
                assert typography["proseSize"] == "15px" and typography["translationSize"] == "15px" and typography["sourceSize"] == "15px", typography
                assert typography["tocSize"] == "14px" and typography["tocTitleSize"] == "16px", typography
                assert page.locator("#source-content .scripture-quote-pair > p.reference").first.inner_text() == "Invocation"
                assert page.locator("#source-content .document-section > p:not(.reference)").first.evaluate("node => getComputedStyle(node).textAlign") == "left"
                assert page.locator("#source-content p.translation").first.evaluate("node => getComputedStyle(node).textAlign") == "left"
                assert page.locator("#source-content .vv-debate > p:not(.vv-debate-label)").first.evaluate("node => getComputedStyle(node).textAlign") == "left"
                assert page.locator("#source-content [lang='sa-Deva']").first.evaluate("node => getComputedStyle(node).textAlign") == "left"
                assert typography["translationWeight"] == "700" and typography["translationColor"] == "rgb(22, 23, 26)", typography
                assert typography["sourceWeight"] == "700" and typography["sourceColor"] == "rgb(22, 23, 26)", typography
                assert typography["outerColor"] == "rgb(255, 255, 255)" and typography["paperColor"] == "rgb(255, 255, 255)", typography
                assert all(
                    row["sourceDisplay"] == "block" and row["sourceVisible"]
                    for row in rail_metrics if row["sourcePresent"]
                ), rail_metrics
                assert all(row["translationsVisible"] for row in rail_metrics), rail_metrics
                assert all(width == "3px" for row in rail_metrics for width in row["railWidths"]), rail_metrics
                assert all(color == "rgb(230, 230, 233)" for row in rail_metrics for color in row["railColors"]), rail_metrics
                assert all(margin == "0px" for row in rail_metrics for margin in row["bottomMargins"]), rail_metrics
                # Each cited passage reads continuously, with spaces between its sentences.
                visvamitra_translation = page.locator(".scripture-quote-pair").filter(has=page.get_by_text("Bhaviṣya Purāṇa 1.16.56–58", exact=True)).locator("p.translation")
                assert visvamitra_translation.count() == 1
                continuous_text = visvamitra_translation.inner_text()
                assert all(fragment in continuous_text for fragment in ["obstacles. Then,", "upon it. Thereupon", "body. This is indeed"]), continuous_text
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Varṇa desktop layout overflows horizontally"
                # The masthead and footer must not overhang the reading panel.
                panel_edges_match = """
                    () => {
                        const main = document.querySelector('main#main-content').getBoundingClientRect();
                        return ['header.sitebar', '.article-footer'].every(selector => {
                            const rect = document.querySelector(selector).getBoundingClientRect();
                            return Math.abs(rect.left - main.left) < 1 && Math.abs(rect.right - main.right) < 1;
                        });
                    }
                """
                assert page.evaluate(panel_edges_match), "Varṇa desktop header/footer misaligned"
                debate_labels = page.locator("#source-content .vv-debate-label strong")
                assert debate_labels.all_text_contents() == ["Objection:", "Reply:", "Objection:", "Reply:"]
                assert debate_labels.evaluate_all("nodes => nodes.every(node => getComputedStyle(node).fontWeight === '700')")
                assert page.locator("#source-content .vv-debate").evaluate_all("nodes => nodes.every(node => node.querySelectorAll(':scope > p:not(.vv-debate-label)').length === 1)")
                assert page.locator("#source-content .document-section > p:not([class]) + p:not([class]), #source-content .document-section > p.argument-chain + p:not([class])").count() == 0


                page.screenshot(path=str(OUT / "varna-vicara-desktop.png"))
                page.set_viewport_size({"width": 390, "height": 844})
                page.reload(wait_until="domcontentloaded")
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Varṇa mobile layout overflows horizontally"
                assert page.locator(".mobile-toc").is_visible(), "Varṇa mobile contents menu is hidden"
                assert page.evaluate(panel_edges_match), "Varṇa mobile header/footer misaligned"
                page.screenshot(path=str(OUT / "varna-vicara-mobile.png"))
                report["varna_vicara"] = {
                    "quote_groups": len(rail_metrics),
                    "sanskrit_source_groups_visible": sum(row["sourceVisible"] for row in rail_metrics),
                    "continuous_translation_groups": sum(row["translationCount"] == 1 for row in rail_metrics),
                    "devanagari": "Sanskrit sources visible; interface labels hidden",
                    "viewport_checks": [1366, 390],
                }

                # Regression: compare each document against the actual reference cascade,
                # not just the presence of a stylesheet link.
                documents = [
                    "varna-vicara", "practical-guide-to-learning-sanskrit",
                    "a-defence-of-the-manusmriti", "a-shashtric-lens-of-varna-part-one",
                    "a-vaishnava-lens-on-vishnu-as-the-supreme-deity",
                    "a-shaiva-lens-on-shiva-as-the-supreme-deity",
                    "meat-eating-in-hinduism-through-the-lens-of-shastra",
                    "a-case-for-the-scriptural-validity-of-the-agamas", "hinduism-on-women",
                ]
                parity = []
                reference = None
                for slug in documents:
                    page.set_viewport_size({"width": 1366, "height": 900})
                    page.goto(base + "articles/" + slug + "/", wait_until="domcontentloaded")
                    page.evaluate("() => document.fonts.ready")
                    sidebar = page.locator(".vd-docs-sidebar")
                    assert sidebar.count() == 0, slug
                    assert page.locator(".vd-mobile-bar").count() == 0, slug
                    assert page.locator("main").bounding_box()["x"] < 236, slug
                    # Compact or grouped contents menus; preserve substantive source figures.
                    links = page.locator("#desktop-toc a").evaluate_all("nodes => nodes.map(n => n.getAttribute('href'))")
                    mobile_links = page.locator("#mobile-toc a").evaluate_all("nodes => nodes.map(n => n.getAttribute('href'))")
                    detailed_counts = {
                        "hinduism-on-women": 22,
                        "a-shashtric-lens-of-varna-part-one": 29,
                        "varna-vicara": 11,
                        "a-vaishnava-lens-on-vishnu-as-the-supreme-deity": 19,
                        "a-shaiva-lens-on-shiva-as-the-supreme-deity": 22,
                    }
                    assert links == mobile_links, (slug, links, mobile_links)
                    if slug in detailed_counts:
                        assert len(links) == detailed_counts[slug], (slug, links)
                        assert page.locator("#desktop-toc .toc-detailed > li > ul").count() > 0, slug
                        assert page.locator("#desktop-toc li ul li ul, #mobile-toc li ul li ul").count() == 0, slug
                    else:
                        assert 5 <= len(links) <= 9, (slug, links)
                        assert page.locator("#desktop-toc li ul, #mobile-toc li ul").count() == 0, slug
                    assert all(page.locator(f'[id="{href[1:]}"]').count() == 1 for href in links), (slug, links)
                    assert page.locator("#source-content .article-cover, #source-content .vishnu-cover-art").count() == 0, slug
                    expected_images = {"a-vaishnava-lens-on-vishnu-as-the-supreme-deity": 2, "hinduism-on-women": 3}
                    assert page.locator("#source-content img").count() == expected_images.get(slug, 0), slug
                    metrics = page.evaluate("""() => {
                        const style = el => getComputedStyle(el);
                        const root = document.querySelector('#source-content');
                        const main = document.querySelector('main#main-content');
                        const toc = document.querySelector('.side-toc .toc a');
                        const title = document.querySelector('.article-head h1');
                        const box = el => Math.round(el.getBoundingClientRect().width);
                        const q = root.querySelector('.scripture-quote-pair > p.translation');
                        const sources = [...root.querySelectorAll('.scripture-quote-pair .revealed-sanskrit p[lang="sa-Deva"], .scripture-quote-pair .revealed-sanskrit div[lang="sa-Deva"], .scripture-quote-pair > p[lang="sa-Deva"]')];
                        const tables = [...root.querySelectorAll('table')];
                        return {
                            layout: [box(main), box(root), style(root).fontFamily, style(root).fontSize,
                                style(root).lineHeight, style(title).fontSize, style(toc).fontSize],
                            quote: q ? [style(q).fontSize, style(q).fontWeight, style(q).borderLeftWidth, style(q).borderLeftColor] : null,
                            sourceCount: sources.length,
                            visibleSources: sources.filter(s => style(s).display !== 'none').length,
                            tables: tables.map(t => ({collapse: style(t).borderCollapse, size: style(t).fontSize,
                                header: style(t.querySelector('th') || t).backgroundColor}))
                        };
                    }""")
                    if reference is None:
                        reference = metrics["layout"]
                    assert metrics["layout"] == reference, (slug, metrics["layout"], reference)
                    if metrics["quote"]:
                        assert metrics["quote"] == ["15px", "700", "3px", "rgb(230, 230, 233)"], (slug, metrics)
                    assert metrics["sourceCount"] == metrics["visibleSources"], (slug, metrics)
                    assert all(t["collapse"] == "collapse" and t["size"] == "15px" for t in metrics["tables"]), (slug, metrics)
                    page.screenshot(path=str(OUT / ("document-" + slug + "-desktop.png")))
                    page.set_viewport_size({"width": 390, "height": 844})
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (slug, "mobile overflow")
                    assert page.locator(".mobile-toc").is_visible(), slug
                    page.screenshot(path=str(OUT / ("document-" + slug + "-mobile.png")))
                    parity.append({"slug": slug, **metrics})
                report["document_style_parity"] = parity

                page.goto(base + "articles/bhavishya-purana-brahmaparvan-chapter-1/", wait_until="domcontentloaded")
                verse = page.locator(".bp-verse").filter(
                    has=page.locator('.bp-reader-toggle[data-bp-view="word-for-word"]')
                ).first
                verse.wait_for(timeout=20000)
                button = verse.locator('.bp-reader-toggle[data-bp-view="word-for-word"]')
                panel = verse.locator('.bp-reader-panel[data-bp-panel="word-for-word"]')
                button.click()
                assert panel.is_visible() and button.get_attribute("aria-pressed") == "true"
                button.click()
                assert not panel.is_visible() and button.get_attribute("aria-pressed") == "false"
                report["bhavishya"] = {"word_for_word_toggle": "opens and closes"}

                page.goto(base + "articles/vishnu-purana-book-1-chapter-1/", wait_until="domcontentloaded")
                verse = page.locator(".gita-verse").first
                verse.wait_for(timeout=20000)
                details = verse.locator(":scope > .gita-controls > details.gita-details")
                assert details.count() == 2, f"Viṣṇu verse has {details.count()} controls"
                labels = details.locator("summary").all_text_contents()
                assert set(labels) == {"Word for Word", "Śrīdhara Sanskrit"}, labels
                details.first.locator("summary").click()
                assert details.first.get_attribute("open") is not None
                details.first.locator("summary").click()
                assert details.first.get_attribute("open") is None
                report["vishnu"] = {"controls": labels, "toggle": "opens and closes"}
                page.screenshot(path=str(OUT / "vishnu.png"))

                page.set_viewport_size({"width": 1366, "height": 900})
                page.goto(base + "books/adi-shankaracharya/tattvabodha/", wait_until="domcontentloaded")
                reader = page.locator('.shankara-content[data-work="tattvabodha"]')
                reader.wait_for(timeout=20000)
                reader.locator(".gita-verse").first.wait_for(timeout=20000)
                assert_site_palette(page)
                fallback = reader.locator(".shankara-reader-error")
                assert fallback.count() == 0, "Tattvabodha reader fallback: " + "; ".join(browser_errors) + " / " + fallback.all_text_contents().__str__()
                assert reader.locator(".gita-contents:visible").count() == 0
                assert reader.locator(".gita-verse").count() == 44, "Tattvabodha did not load all 44 units"
                box = reader.locator(".shankara-reading-grid").bounding_box()
                body_box = page.locator("body").bounding_box()
                assert abs(box["x"] + box["width"] / 2 - (body_box["x"] + body_box["width"] / 2)) <= 55, f"Tattvabodha column is off center: {box}"
                report["tattvabodha"] = {"contents_list": "absent", "text": "continuous"}
                page.screenshot(path=str(OUT / "tattvabodha.png"))
                assert not javascript_errors, "Browser JavaScript errors: " + "; ".join(javascript_errors)
                browser.close()
        finally:
            server.shutdown()
        (OUT / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
        print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    run()


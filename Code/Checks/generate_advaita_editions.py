#!/usr/bin/env python3
"""Generate accessible, canonical reading editions from the existing Advaita JSON.

The interactive reader remains unchanged. These real HTML pages are useful to
readers without JavaScript and let search engines discover individual works.
Never invent text, translation, authorship or completion claims.
"""
from html import escape
from pathlib import Path
from urllib.parse import urlparse
import json
import re
import unicodedata

LIBRARY = "/advaita/books/adi-shankaracharya/"
EDITIONS = LIBRARY + "editions/"
STYLE = """
<style>
html body[data-vd-docs="1"].vd-edition-page main.vd-edition {
    width:100%; max-width:900px!important; margin-inline:auto!important;
    padding:30px clamp(16px,4vw,42px) 60px!important;
    box-sizing:border-box; color:#252934; background:#fff;
    font:400 16px/1.7 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
}
.vd-edition h1 {font-size:clamp(25px,4vw,34px);line-height:1.3;letter-spacing:-.025em;margin:0 0 14px}
.vd-edition .vd-edition-kicker,.vd-edition .vd-edition-meta {color:#626675;font-size:14px}
.vd-edition .vd-edition-actions {display:flex;flex-wrap:wrap;gap:8px 20px;margin:18px 0 22px}
.vd-edition a {color:#5143b7}
.vd-edition .vd-edition-entry {padding:18px 0;border-top:1px solid #e0e2e7;min-width:0;overflow-wrap:anywhere;scroll-margin-top:90px}
.vd-edition .vd-edition-entry h2 {font-size:15px!important;line-height:1.4;color:#565b69;margin:0 0 9px;font-weight:600}
html body[data-vd-docs="1"].vd-edition-page .vd-edition .vd-edition-sa {
    display:block!important; visibility:visible!important; white-space:pre-wrap;
    color:#242424; font:700 18px/1.8 "Noto Serif Devanagari",serif!important;
    margin:8px 0; overflow-wrap:anywhere;
}
.vd-edition .vd-edition-en {white-space:pre-wrap;line-height:1.75;margin:12px 0}
.vd-edition details {padding:8px 0;max-width:100%;overflow-wrap:anywhere}
.vd-edition details summary {cursor:pointer;color:#5143b7;font-size:14px}
.vd-edition details p {white-space:pre-wrap}
.vd-edition .vd-edition-list {list-style:none;padding:0;margin:20px 0}
.vd-edition .vd-edition-list li {padding:10px 0;border-bottom:1px solid #e0e2e7}
.vd-edition .vd-edition-list small {display:block;color:#626675;margin-top:4px}
.vd-edition .vd-edition-source {border-block:1px solid #e0e2e7;margin:16px 0 22px;padding:10px 0}
.vd-edition .vd-edition-source p {font-size:14px;margin:7px 0}
@media(max-width:760px){.vd-edition .vd-edition-entry{padding-block:16px}.vd-edition .vd-edition-actions a{padding-block:5px}}
</style>
"""

def value(obj, field):
    v = obj.get(field, "")
    return v.strip() if isinstance(v, str) else ""

def text(v):
    return escape(str(v), quote=True)

def latin(value_):
    return "".join(c for c in unicodedata.normalize("NFKD", value_) if not unicodedata.combining(c))

def label_for(data, slug):
    # Existing titles sometimes contain "Complete ... Reader"; avoid making
    # a completeness claim in metadata when a source records missing passages.
    return value(data, "title").split(" — ", 1)[0].strip() or slug.replace("-", " ").title()

def external_link(url, label):
    parsed = urlparse(url)
    if parsed.scheme in ("http", "https") and parsed.netloc and parsed.netloc != "hinduismlibrary.github.io":
        return f'<p><a href="{text(url)}">{text(label)}</a></p>'
    return ""

def page(title, description, body):
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{text(title)} | Vivekadrishti</title>'
        f'<meta name="description" content="{text(description)}">'
        '<link rel="stylesheet" href="/advaita/assets/css/site.css">'
        + STYLE + '</head><body class="vd-edition-page">'
        '<a class="skip-link" href="#edition-main">Skip to text</a>'
        '<main id="edition-main" class="vd-edition" data-pagefind-body>'
        + body + '</main><script src="/advaita/assets/js/site.js?v=20261216-defending-dharma-3"></script>'
        '</body></html>\n'
    )

def generate_editions(site: Path) -> tuple[int, int]:
    data_root = site / "assets/data/shankara"
    target = site / "books/adi-shankaracharya/editions"
    target.mkdir(parents=True, exist_ok=True)
    inventory = []
    total = 0
    for path in sorted(data_root.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        slug = path.stem
        units = data.get("units")
        if data.get("id") != slug or not re.fullmatch(r"[a-z0-9-]+", slug) or not isinstance(units, list) or not units:
            raise ValueError(f"Invalid Advaita edition source: {path}")
        label = label_for(data, slug)
        search_label = latin(label)
        count = len(units)
        has_translation = any(value(unit, "translation") for unit in units)
        title = search_label + (": Sanskrit Text and English Translation" if has_translation else ": Sanskrit Text")
        description = (
            f"Read {search_label}, an Advaita Vedanta text, in Sanskrit"
            + (" with available English translations" if has_translation else "")
            + f". Browse {count} published passages, source credits and the interactive reader."
        )
        subtitle = value(data, "subtitle")
        author = value(data, "author")
        source = data.get("source") if isinstance(data.get("source"), dict) else {}
        source_notes = []
        for key, name in (
            ("edition", "Edition"), ("attribution", "Attribution"), ("entry", "Text entry"),
            ("repository", "Repository"), ("license", "License"), ("note", "Source note"),
            ("digitalText", "Digital text"), ("english", "English edition"),
        ):
            if value(source, key):
                source_notes.append(f"<p><strong>{name}:</strong> {text(value(source, key))}</p>")
        source_notes.append(external_link(value(source, "url"), "Source edition"))
        source_notes.append(external_link(value(source, "licenseUrl"), "Source license"))
        if value(data, "translationCredit"):
            source_notes.append(f'<p><strong>Translation credit:</strong> {text(value(data,"translationCredit"))}</p>')
        if value(source, "changes"):
            source_notes.append(f'<details><summary>Transcription and editorial changes</summary><p>{text(value(source,"changes"))}</p></details>')
        if not value(source, "changes") and value(data, "changes"):
            source_notes.append(f'<details><summary>Editorial changes</summary><p>{text(value(data,"changes"))}</p></details>')
        expected = data.get("expectedSourceUnits")
        coverage_note = value(data, "progressNote")
        if isinstance(expected, int) and expected > count:
            coverage_note = (coverage_note + " " if coverage_note else "") + f"{count} of {expected} expected source units are present."
        if data.get("sourceInventoryComplete") is False and not coverage_note:
            coverage_note = "This is a work in progress. Only the currently published passages are included."
        interactive = LIBRARY + "book-chapter.html?work=" + slug + "&full=1"
        body = [
            '<p class="vd-edition-kicker"><a href="' + EDITIONS + '">Advaita text editions</a></p>',
            f'<h1>{text(label)}</h1>',
            f'<p class="vd-edition-meta">{text(subtitle or author or "Advaita Vedānta")}</p>',
            f'<p>{count} published passages · Sanskrit' + (' and available English translations' if has_translation else '') + '</p>',
            '<div class="vd-edition-actions">',
            f'<a href="{text(interactive)}">Open interactive reader and word meanings</a>',
            f'<a href="{LIBRARY}">Advaita library</a></div>',
        ]
        if coverage_note:
            body.append(f'<p class="vd-edition-meta">{text(coverage_note)}</p>')
        if source_notes:
            body.append('<details class="vd-edition-source"><summary>Source, translation and license</summary>' + ''.join(source_notes) + '</details>')
        ids = set()
        for i, unit in enumerate(units, 1):
            identifier = value(unit, "id")
            if not identifier or identifier in ids:
                raise ValueError(f"{slug}: invalid unit ID at {i}")
            ids.add(identifier)
            heading = value(unit, "label") or f'Passage {unit.get("number") or i}'
            body.append(f'<article class="vd-edition-entry" id="{text(identifier)}"><h2>{text(heading)}</h2>')
            if value(unit, "deva"):
                body.append(f'<p class="vd-edition-sa" lang="sa-Deva">{text(value(unit,"deva"))}</p>')
            if value(unit, "translation"):
                body.append(f'<p class="vd-edition-en" lang="en">{text(value(unit,"translation"))}</p>')
            if value(unit, "iast"):
                body.append(f'<details><summary>Transliteration</summary><p lang="sa-Latn">{text(value(unit,"iast"))}</p></details>')
            if value(unit, "editionTranslation") and value(unit, "editionTranslation") != value(unit, "translation"):
                body.append(f'<details><summary>Edition translation</summary><p lang="en">{text(value(unit,"editionTranslation"))}</p></details>')
            body.append('</article>')
        body.append(f'<p><a href="{EDITIONS}">Browse all Advaita editions</a></p>')
        folder = target / slug
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(page(title, description, "\n".join(body)), encoding="utf-8")
        inventory.append((slug, label, count, subtitle or author))
        total += count
    if not inventory:
        raise RuntimeError("No Advaita source editions generated")
    listing = [
        '<h1>Advaita Vedānta Text Editions</h1>',
        '<p>Browse individual Sanskrit works and available English translations. Each edition is readable without JavaScript; the interactive reader also offers word meanings and study controls.</p>',
        f'<p><a href="{LIBRARY}">Return to the interactive Advaita library</a></p>',
        '<ul class="vd-edition-list">',
    ]
    for slug, label, count, subtitle in sorted(inventory, key=lambda item: latin(item[1]).casefold()):
        listing.append(f'<li><a href="{EDITIONS}{slug}/">{text(label)}</a><small>{count} published passages' + (f' · {text(subtitle)}' if subtitle else '') + '</small></li>')
    listing.append('</ul>')
    (target / "index.html").write_text(page("Advaita Vedanta Text Editions: Sanskrit and English", "Read individual Advaita Vedanta works in accessible Sanskrit and English editions, with source attribution and links to interactive study readers.", "\n".join(listing)), encoding="utf-8")

    # A visible link from the existing catalogue makes every new edition
    # reachable through ordinary HTML anchors while preserving reader links.
    directory = site / "books/adi-shankaracharya/index.html"
    original = directory.read_text(encoding="utf-8")
    if EDITIONS not in original:
        marker = '<nav id="collection-navigation"'
        at = original.index(marker)
        original = original[:at] + f'<p class="ad-directory-intro"><a href="{EDITIONS}">Browse Sanskrit and English text editions</a></p>\n      ' + original[at:]
        directory.write_text(original, encoding="utf-8")
    return len(inventory), total

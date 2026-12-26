#!/usr/bin/env python3
"""Prepare the committed static site for its GitHub Pages deployment."""
from __future__ import annotations

import argparse
import os
import re
from html import escape
from pathlib import Path
from site_seo import base_url_for, prepare_site_seo, url_for_page
from generate_advaita_editions import generate_editions
import json

CACHE_VERSION = "20261226-firehymn-chapter-1-1-12"
ARTICLE_STANDARD_ASSET_VERSION = "20261121-joined-quote-rail-1"
DEFAULT_REPOSITORY = "hinduismlibrary/advaita"
ROOT_HOME_PATHS = frozenset({"index.html", "Website/index.html"})

PAIR_CSS_ASSETS = (
    "/advaita/assets/css/site.css",
    "/advaita/assets/css/gita-bhavishya-exact.css",
    "/advaita/assets/css/bhavishya-reader.css",
    "/advaita/assets/css/bhagavatam-canto2-verse-layout-v7.css",
    "/advaita/assets/css/shankara-reader-standard.css",
    "/advaita/assets/css/mandukya-editorial-reader.css",
    "/advaita/assets/css/mmk-reader.css",
    "/advaita/assets/css/puranas/current/vishnu-purana-chapter-reader.css",
)

PAIR_JS_ASSETS = (
    "/advaita/assets/js/bhagavatam-canto2.js",
    "/advaita/assets/js/bhagavad-gita.js",
    "/advaita/assets/js/bhagavad-gita-sridhara-all.js",
    "/advaita/assets/js/bhavishya-live-reader.js",
    "/advaita/assets/js/mandukya-editorial-reader.js",
    "/advaita/assets/js/shaiva-complete-reader.js",
)
TEXT_SUFFIXES = frozenset({".html", ".css", ".js", ".mjs", ".json", ".xml", ".svg", ".txt", ".md", ".csv", ".webmanifest", ".map"})
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SITE = REPO_ROOT / "site"
MMK_PREFIX = "articles/mulamadhyamakakarika-with-chandrakirti"
SITE_JS_URL = re.compile(
    r"""/advaita/assets/js/site\.js(?:\?[^"'\s>]*)?""",
    re.IGNORECASE,
)
BHAVISHYA_CONTROLS_URL = re.compile(
    r"""/advaita/assets/js/bhavishya-controls\.js(?:\?[^"'\s>]*)?""",
    re.IGNORECASE,
)
SHANKARA_READER_URL = re.compile(
    r"""/advaita/assets/js/shankara-reader\.js(?:\?[^"'\s>]*)?""",
    re.IGNORECASE,
)
SHANKARA_READER_RUNTIME_URL = re.compile(
    r"""/advaita/assets/js/shankara-reader-runtime\.js(?:\?[^"'\s>]*)?""",
    re.IGNORECASE,
)
SITE_CHROME_JS_URL = re.compile(
    r"""/advaita/assets/js/site-chrome\.js(?:\?[^"'\s>]*)?""",
    re.IGNORECASE,
)
BHAGAVATAM_READER_URL = re.compile(
    r"""/advaita/assets/js/bhagavatam-sridhara-reader\.js(?:\?[^"'\s>]*)?""",
    re.IGNORECASE,
)

BHAGAVATAM_CLARITY_SCRIPT = re.compile(
    r"""\s*<script\b(?=[^>]*\bsrc=["'][^"']*/assets/js/bhagavatam-sridhara-clarity\.js(?:\?[^"']*)?["'])[^>]*>\s*</script>""",
    re.IGNORECASE,
)
ARTICLE_STANDARD_JS_URL = re.compile(
    r"""/advaita/assets/js/article-standard\.js(?:\?[^"'\s>]*)?""",
    re.IGNORECASE,
)
ARTICLE_STANDARD_CSS_URL = re.compile(
    r"""/advaita/assets/css/article-standard\.css(?:\?[^"'\s>]*)?""",
    re.IGNORECASE,
)
WORD_SUMMARY = re.compile(r"(<summary\b[^>]*>)\s*Word[-– ]for[-– ]word\s*(</summary>)", re.IGNORECASE)
CHROME_LINK_TAG = re.compile(r"""<link\b(?=[^>]*\bsite-chrome\.css)[^>]*>""", re.IGNORECASE)
CHROME_LINK_HREF = re.compile(r"""\bhref\s*=\s*(["'])[^"']*site-chrome\.css(?:\?[^"']*)?\1""", re.IGNORECASE)
HEAD_CLOSE = re.compile(r"</head\s*>", re.IGNORECASE)
HEAD_OPEN = re.compile(r"<head\b[^>]*>", re.IGNORECASE)
HTML_DOC = re.compile(r"<html\b", re.IGNORECASE)
BODY_TAG = re.compile(r"<body\b[^>]*>", re.IGNORECASE)
CLASS_ATTR = re.compile(r"""\bclass\s*=\s*(["'])([^"']*)\1""", re.IGNORECASE)
ISOLATED_READER = re.compile(r"\bdata-reader-isolated\s*=\s*([\"'])mandukya\1", re.IGNORECASE)
VP_CSS_LINK = re.compile(r"\s*<link\b[^>]*vishnu-purana-chapter-reader\.css[^>]*>", re.IGNORECASE)


def remove_nonroot_home_markers(content: str, relative: str) -> str:
    """Reserve the homepage layout hooks for the actual root index only."""
    if relative in ROOT_HOME_PATHS:
        return content
    body = BODY_TAG.search(content)
    if not body:
        return content
    tag = body.group(0)
    tag = re.sub(r"""\s+id\s*=\s*(["'])home-directory\1""", "", tag, flags=re.IGNORECASE)
    class_match = CLASS_ATTR.search(tag)
    if class_match:
        classes = [name for name in class_match.group(2).split() if name != "home-page"]
        tag = tag[:class_match.start(2)] + " ".join(classes) + tag[class_match.end(2):]
    if tag == body.group(0):
        return content
    return content[:body.start()] + tag + content[body.end():]


def ensure_shared_chrome(content: str, relative: str = "") -> str:
    if not HTML_DOC.search(content) or not BODY_TAG.search(content):
        return content
    # The Māṇḍūkyakārikā reader has a complete, page-specific masthead and
    # navigation. Keep deployment preparation from adding a second chrome.
    if ISOLATED_READER.search(content):
        return content
    # Standardized article pages keep their accessible header; the shared script
    # enhances that header in place and initializes its page TOC.

    is_homepage = relative in ROOT_HOME_PATHS
    if is_homepage:
        content = CHROME_LINK_TAG.sub("", content)
    else:
        versioned_href = f'/advaita/assets/css/site-chrome.css?v={CACHE_VERSION}'
        chrome_link = CHROME_LINK_TAG.search(content)
        if chrome_link:
            tag = chrome_link.group(0)
            if CHROME_LINK_HREF.search(tag):
                tag = CHROME_LINK_HREF.sub(f'href="{versioned_href}"', tag, count=1)
                content = content[:chrome_link.start()] + tag + content[chrome_link.end():]
        else:
            link = f'  <link rel="stylesheet" href="{versioned_href}">\n'
            head_close = HEAD_CLOSE.search(content)
            if head_close:
                content = content[:head_close.start()] + link + content[head_close.start():]
            else:
                head_open = HEAD_OPEN.search(content)
                if head_open:
                    content = content[:head_open.end()] + "\n" + link + content[head_open.end():]

    body = BODY_TAG.search(content)
    if body:
        tag = body.group(0)
        class_match = CLASS_ATTR.search(tag)
        if class_match:
            classes = class_match.group(2).split()
            if "vd-chrome-page" not in classes:
                classes.append("vd-chrome-page")
                replacement = tag[:class_match.start(2)] + " ".join(classes) + tag[class_match.end(2):]
                content = content[:body.start()] + replacement + content[body.end():]
        else:
            replacement = tag[:-1] + ' class="vd-chrome-page">'
            content = content[:body.start()] + replacement + content[body.end():]

    return content



VARNA_THEME_HREF = "/advaita/assets/css/varna-sitewide.css?v=20261207-published-reference-1"

SHARED_CHROME_SCRIPT = re.compile(
    r"""<script\b(?=[^>]*\bsrc=["'][^"']*/assets/js/(?:site|site-chrome)\.js(?:\?[^"']*)?["'])[^>]*>""",
    re.IGNORECASE,
)


def ensure_native_reader_chrome_loader(content: str, relative: str) -> str:
    if relative in ROOT_HOME_PATHS:
        return content
    if 'data-article-standard="1"' not in content and 'data-article-tool="1"' not in content:
        return content
    if SHARED_CHROME_SCRIPT.search(content):
        return content
    loader = f'<script defer src="/advaita/assets/js/site-chrome.js?v={CACHE_VERSION}"></script>\n'
    return HEAD_CLOSE.sub(loader + "</head>", content, count=1)


def ensure_varna_theme(content: str, relative: str) -> str:
    # Document pages directly load the exact Varṇa Vicāra editorial cascade.
    # Do not append the competing approximate sitewide article theme.
    if relative == "articles/varna-vicara/index.html" or (
        'data-article-standard="1"' in content
        and '/assets/css/varna-vicara-editorial.css' in content
    ):
        return content
    body = BODY_TAG.search(content)
    head = HEAD_CLOSE.search(content)
    if not body or not head:
        return content
    tag = body.group(0)
    match = CLASS_ATTR.search(tag)
    classes = match.group(2).split() if match else []
    if "vd-varna-theme" not in classes:
        classes.append("vd-varna-theme")
    if "article-standard-page" in classes and "docs-quote-format" in classes and "advaita-standard-reader" not in classes and 'id="source-content"' in content and "vd-varna-article" not in classes:
        classes.append("vd-varna-article")
    replacement = (tag[:match.start(2)] + " ".join(classes) + tag[match.end(2):]) if match else (tag[:-1] + ' class="' + " ".join(classes) + '">')
    content = content[:body.start()] + replacement + content[body.end():]
    if VARNA_THEME_HREF not in content:
        head = HEAD_CLOSE.search(content)
        content = content[:head.start()] + f'<link rel="stylesheet" href="{VARNA_THEME_HREF}" data-varna-theme="1">\n' + content[head.start():]
    return content



DOCS_DESIGN_VERSION = "20261224-home-style-reader-skin-15"
def ensure_docs_design(content: str, relative: str) -> str:
    """Apply the shared reading skin and mark each page for its matching rules."""
    if not BODY_TAG.search(content) or not HEAD_CLOSE.search(content):
        return content
    if relative.startswith(("assets/", "articles/source")):
        return content
    if re.search(r'<meta\b[^>]*http-equiv=["\x27]refresh', content, re.I):
        return content

    route = relative.removesuffix("index.html").removesuffix(".html").rstrip("/")
    # Only the actual root index keeps the homepage palette and directory layout.
    is_root_home = relative in ROOT_HOME_PATHS
    needs_reader_skin = not is_root_home

    # Some generated pages already contain the marker or an older stylesheet
    # link. Keep this step idempotent while still refreshing that link version.
    docs_link = re.compile(r'<link\b[^>]*docs-design\.css[^>]*>', re.IGNORECASE)
    if needs_reader_skin:
        # Put the shared reader skin after every legacy stylesheet so its
        # palette and layout rules consistently win the page cascade.
        content = docs_link.sub("", content)
        content = HEAD_CLOSE.sub(
            f'<link rel="stylesheet" href="/advaita/assets/css/docs-design.css?v={DOCS_DESIGN_VERSION}">\n</head>',
            content, count=1)
    body = BODY_TAG.search(content)
    if not body:
        return content
    tag = body.group(0)
    class_match = CLASS_ATTR.search(tag)
    if class_match:
        classes = class_match.group(2).split()
        if "vd-docs-reader" not in classes:
            classes.append("vd-docs-reader")
        tag = tag[:class_match.start(2)] + " ".join(classes) + tag[class_match.end(2):]
    else:
        tag = tag[:-1] + ' class="vd-docs-reader">'

    if not re.search(r'\bdata-vd-docs\s*=', tag, re.IGNORECASE):
        tag = tag[:-1] + ' data-vd-docs="1">'

    # Keep only the compact mobile brand/search bar on the homepage. Reader
    # pages keep their chapter and verse contents in the reading flow.
    home_mobile = (
        '<div class="hp-mobile-home-bar" data-pagefind-ignore>'
        '<a class="vd-mobile-brand" href="/advaita/">Vivekadrishti</a>'
        '<a class="vd-mobile-search" href="/advaita/search/" aria-label="Search the library"><span aria-hidden="true"></span></a>'
        '</div>'
    )
    add_home_mobile = (
        is_root_home
        and not re.search(r'class=["\x27][^"\x27]*\bhp-mobile-home-bar\b', content, re.IGNORECASE)
    )
    prefix = home_mobile if add_home_mobile else ""
    content = content[:body.start()] + tag + prefix + content[body.end():]
    return content


def prepare(site: Path) -> tuple[int, int]:
    html_files = sorted(site.rglob("*.html"))
    if not html_files:
        raise RuntimeError(f"No HTML pages found under {site}")

    changed_pages = 0
    repaired_mmk_pages = 0
    for page in html_files:
        relative = page.relative_to(site).as_posix()
        content = page.read_text(encoding="utf-8")
        updated = content.replace("https://krishnavyasmuni.github.io/advaita", "https://hinduismlibrary.github.io/advaita")
        for old, new in {
            "/advaita/introduction-to-hinduism/": "/advaita/pages/introduction-to-hinduism/",
            "/advaita/indology/": "/advaita/pages/indology/",
            "/advaita/purana-library/": "/advaita/pages/purana-library/",
        }.items():
            updated = updated.replace(old, new)
        # Old previous/next links referred to unpublished works. The collection
        # is the useful destination; do not invent a replacement transcription.
        updated = re.sub(
            r'''<a\b[^>]*href=["']/advaita/books/adi-shankaracharya/(?:jivanmukti-viveka|prasthanabheda)/["'][^>]*>[\s\S]*?</a>''',
            '<a href="/advaita/books/adi-shankaracharya/">All Advaita texts</a>',
            updated,
            flags=re.IGNORECASE,
        )
        updated = SITE_JS_URL.sub(f"/advaita/assets/js/site.js?v={CACHE_VERSION}", updated)
        updated = SITE_CHROME_JS_URL.sub(f"/advaita/assets/js/site-chrome.js?v={CACHE_VERSION}", updated)
        updated = BHAGAVATAM_READER_URL.sub(f"/advaita/assets/js/bhagavatam-sridhara-reader.js?v={CACHE_VERSION}", updated)
        if 'data-bhagavatam-reader' in updated:
            updated = BHAGAVATAM_CLARITY_SCRIPT.sub('', updated)
        updated = ARTICLE_STANDARD_JS_URL.sub(f"/advaita/assets/js/article-standard.js?v={ARTICLE_STANDARD_ASSET_VERSION}", updated)
        updated = ARTICLE_STANDARD_CSS_URL.sub(f"/advaita/assets/css/article-standard.css?v={ARTICLE_STANDARD_ASSET_VERSION}", updated)
        updated = re.sub(r'/advaita/assets/css/varna-vicara-editorial\.css(?:\?[^"\'\s>]*)?', '/advaita/assets/css/varna-vicara-editorial.css?v=20261213-grouped-contents-3', updated)
        updated = BHAVISHYA_CONTROLS_URL.sub(f"/advaita/assets/js/bhavishya-controls.js?v={CACHE_VERSION}", updated)
        updated = SHANKARA_READER_URL.sub(f"/advaita/assets/js/shankara-reader.js?v={CACHE_VERSION}", updated)
        updated = SHANKARA_READER_RUNTIME_URL.sub(f"/advaita/assets/js/shankara-reader-runtime.js?v={CACHE_VERSION}", updated)
        for asset_path in (*PAIR_CSS_ASSETS, *PAIR_JS_ASSETS):
            updated = re.sub(
                re.escape(asset_path) + r"(?:\?[^\"'\s>]*)?",
                f"{asset_path}?v={CACHE_VERSION}",
                updated,
                flags=re.IGNORECASE,
            )
        updated = WORD_SUMMARY.sub(r'\1Word for Word\2', updated)
        updated = remove_nonroot_home_markers(updated, relative)
        updated = ensure_shared_chrome(updated, relative)
        updated = ensure_native_reader_chrome_loader(updated, relative)

        if relative.startswith(MMK_PREFIX + "/"):
            before = updated
            body = BODY_TAG.search(updated)
            if body:
                tag = body.group(0)
                class_match = CLASS_ATTR.search(tag)
                if class_match:
                    classes = class_match.group(2).split()
                    cleaned = " ".join(name for name in classes if name != "vp-book-1")
                    if cleaned != class_match.group(2):
                        replacement = tag[:class_match.start(2)] + cleaned + tag[class_match.end(2):]
                        updated = updated[:body.start()] + replacement + updated[body.end():]
            updated = VP_CSS_LINK.sub("", updated)
            if updated != before:
                repaired_mmk_pages += 1
            final_body = BODY_TAG.search(updated)
            if final_body:
                class_match = CLASS_ATTR.search(final_body.group(0))
                if class_match and "vp-book-1" in class_match.group(2).split():
                    raise RuntimeError(f"Vishnu Purana Book 1 styling remains on {page}")
            if "vishnu-purana-chapter-reader.css" in updated:
                raise RuntimeError(f"Vishnu Purana reader CSS remains on {page}")

        # Native article navigation uses the same destinations as the shared header.
        if 'data-article-standard="1"' in updated or 'data-article-tool="1"' in updated:
            def align_navigation(match):
                nav = match.group(0)
                if '/advaita/pages/purana-library/' not in nav:
                    nav = nav.replace('<a href="/advaita/pages/indology/">Indology</a>', '<a href="/advaita/pages/purana-library/">Puranas</a><a href="/advaita/pages/indology/">Indology</a>')
                return nav
            updated = re.sub(r'<nav aria-label="Primary navigation">[\s\S]*?</nav>', align_navigation, updated)
        is_home_template = relative in ROOT_HOME_PATHS
        if not is_home_template:
            updated = ensure_varna_theme(updated, relative)
        if not is_home_template and HEAD_CLOSE.search(updated) and BODY_TAG.search(updated) and 'reading-layout.css' not in updated:
            updated = HEAD_CLOSE.sub('<link rel="stylesheet" href="/advaita/assets/css/reading-layout.css?v=20261209-consistency-4">\\n</head>', updated, count=1)
        # Retain the historical #documents URL, but give legacy mobile headers
        # the same subject-based terminology as the new library.
        updated = re.sub(r'(<a\b[^>]*href="/advaita/#documents"[^>]*>)Documents(</a>)', r'\1Defending Dharma\2', updated)
        updated = ensure_docs_design(updated, relative)
        if updated != content:
            page.write_text(updated, encoding="utf-8")
            changed_pages += 1

    return changed_pages, repaired_mmk_pages


def rewrite_project_base(site: Path, repository: str) -> int:
    owner, separator, repository_name = repository.partition("/")
    if not separator or not owner or not repository_name:
        raise RuntimeError(f"Invalid GitHub repository: {repository!r}")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", repository_name):
        raise RuntimeError(f"Invalid GitHub repository name: {repository!r}")
    if repository_name.casefold() == "advaita":
        return 0

    # User and organization Pages repositories publish at the host root.
    is_user_site = repository_name.casefold() == f"{owner}.github.io".casefold()
    replacement = "" if is_user_site else f"/{repository_name}"
    changed_files = 0
    for path in site.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        updated = content.replace("/advaita", replacement)
        if updated != content:
            path.write_text(updated, encoding="utf-8")
            changed_files += 1
    return changed_files


def create_legacy_project_redirects(site: Path, repository: str) -> int:
    owner, separator, repository_name = repository.partition("/")
    if not separator or not owner or not repository_name:
        raise RuntimeError(f"Invalid GitHub repository: {repository!r}")
    is_user_site = repository_name.casefold() == f"{owner}.github.io".casefold()
    if not is_user_site:
        return 0

    base_url = base_url_for(repository)
    pages = [
        path for path in sorted(site.rglob("*.html"))
        if not path.relative_to(site).as_posix().startswith("advaita/")
    ]
    legacy_root = site / "advaita"
    changed = 0

    for page in pages:
        relative = page.relative_to(site).as_posix()
        target_url = url_for_page(relative, base_url)
        escaped_url = escape(target_url, quote=True)
        js_url = json.dumps(target_url, ensure_ascii=False).replace("<", "\\u003c")
        redirect = (
            "<!doctype html>\n"
            '<html lang="en"><head><meta charset="utf-8">\n'
            '<meta name="robots" content="noindex,follow">\n'
            '<meta name="legacy-pages-redirect" content="true">\n'
            f'<link rel="canonical" href="{escaped_url}">\n'
            f'<meta http-equiv="refresh" content="0;url={escaped_url}">\n'
            "<title>Page moved</title>\n"
            f"<script>window.location.replace({js_url});</script>\n"
            f'</head><body><p>This page has moved. <a href="{escaped_url}">Open the new location</a>.</p></body></html>\n'
        )
        destination = legacy_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and destination.read_text(encoding="utf-8") == redirect:
            continue
        destination.write_text(redirect, encoding="utf-8")
        changed += 1

    return changed

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=DEFAULT_SITE)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPOSITORY))
    args = parser.parse_args()
    site = args.site.resolve()
    editions, passages = generate_editions(site)
    print(f"Generated {editions} searchable Advaita editions with {passages} published source passages.")
    changed, repaired = prepare(site)
    rewritten = rewrite_project_base(site, args.repository)
    redirects = create_legacy_project_redirects(site, args.repository)
    seo_changed, sitemap_pages = prepare_site_seo(site, args.repository)
    print(f"Prepared {changed} HTML pages for cache-safe deployment.")
    print(f"Removed the mismatched Vishnu Purana reader styling from {repaired} MMK pages.")
    print(f"Rewrote the Pages project path in {rewritten} files for {args.repository}.")
    print(f"Created or updated {redirects} legacy /advaita route redirects.")
    print(f"Updated SEO metadata on {seo_changed} full HTML pages.")
    print(f"Generated sitemap.xml with {sitemap_pages} canonical indexable URLs.")


if __name__ == "__main__":
    main()


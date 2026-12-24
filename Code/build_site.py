#!/usr/bin/env python3
"""Assemble the original public URL tree from the organized source folders."""
from html import escape, unescape
import json
import re
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
MOUNTS = (
    ("Scriptures/Gita", "articles"),
    ("Scriptures/Bhavishya", "articles"),
    ("Scriptures/Vishnu", "articles"),
    ("Scriptures/Bhagavata", "articles"),
    ("Scriptures/Mimamsa", "articles"),
    ("Scriptures/Madhyamaka", "articles/mulamadhyamakakarika-with-chandrakirti"),
    ("Scriptures/Advaita", "books/adi-shankaracharya"),
    ("Scriptures/Puranas", "books/puranas"),
    ("Scriptures/Indexes", "pages"),
    ("Scriptures/Data", "assets/data"),
    ("Scriptures", ""),
    ("Articles/Images", "assets/images"),
    ("Articles/PDFs", "assets/pdfs"),
    ("Articles/Sources", "assets/data"),
    ("Articles", "articles"),
    ("Other/Pages", "pages"),
    ("Other/Links", ""),
    ("Other", "articles"),
    ("Website/Media", "assets/media"),
    ("Website", ""),
    ("Code/CSS", "assets/css"),
    ("Code/JS", "assets/js"),
    ("Code/Templates", "assets/templates"),
)


def generate_bhagavatam_chapter_pages(site: Path) -> int:
    """Create one crawlable route for each named Bhāgavatam chapter."""
    index_path = ROOT / "Scriptures/Indexes/bhagavatam-with-sridhara-bhasya.page.html"
    manifest_path = ROOT / "Scriptures/Data/bhagavatam-sridhara-reader-manifest.json"
    index = index_path.read_text(encoding="utf-8")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    catalog_match = re.search(
        r'<script type="application/json" id="bhagavatam-chapter-catalog">([\s\S]*?)</script>',
        index,
    )
    if not catalog_match:
        raise RuntimeError("Missing embedded Bhāgavatam chapter catalog.")
    chapter_titles = json.loads(catalog_match.group(1))
    if not isinstance(chapter_titles, dict):
        raise RuntimeError("Bhāgavatam chapter catalog must be an object.")
    for canto, titles in chapter_titles.items():
        if not isinstance(titles, dict):
            raise RuntimeError(f"Bhāgavatam Canto {canto} chapter titles must be an object.")
        for chapter, topic in titles.items():
            if not str(topic).strip():
                raise RuntimeError(f"Missing topic for Bhāgavatam Canto {canto}, Chapter {chapter}.")
    expected = {
        (str(int(canto)), str(chapter))
        for canto, config in manifest["cantos"].items()
        for chapter in range(1, int(config["chapter_count"]) + 1)
    }
    actual = {
        (canto, chapter)
        for canto, titles in chapter_titles.items()
        for chapter in titles
    }
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise RuntimeError(f"Bhāgavatam chapter index mismatch; missing={missing[:5]}, extra={extra[:5]}.")

    created = 0
    for canto, titles in chapter_titles.items():
        canto_number = int(canto)
        title_json = escape(json.dumps(titles, ensure_ascii=False, separators=(",", ":")), quote=True)
        canto_page = site / "articles" / f"srimad-bhagavatam-canto-{canto_number:02d}-sridhara-svami" / "index.html"
        if not canto_page.is_file():
            raise RuntimeError(f"Missing Canto reader page: {canto_page}")
        canto_html = canto_page.read_text(encoding="utf-8")
        marker = f'data-bhagavatam-reader data-canto="{canto_number}"'
        replacement = marker + f' data-canto-index="true" data-chapter-titles="{title_json}"'
        if marker not in canto_html:
            raise RuntimeError(f"Could not identify reader root in {canto_page}")
        canto_page.write_text(canto_html.replace(marker, replacement, 1), encoding="utf-8")

        for chapter, topic in titles.items():
            chapter_number = int(chapter)
            route = (
                f"srimad-bhagavatam-canto-{canto_number:02d}-"
                f"chapter-{chapter_number:02d}-sridhara-svami"
            )
            output = site / "articles" / route / "index.html"
            if output.exists():
                raise RuntimeError(f"Generated Bhāgavatam route already exists: {output}")
            escaped_topic = escape(topic)
            escaped_attribute = escape(topic, quote=True)
            description = escape(
                f"Read Śrīmad-Bhāgavatam Canto {canto_number}, Chapter {chapter_number}: "
                f"{topic}. Sanskrit verses, English translation and Śrīdhara Svāmī's commentary.",
                quote=True,
            )
            page = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="description" content="{description}">
  <meta name="color-scheme" content="light">
  <title>Śrīmad-Bhāgavatam Canto {canto_number}, Chapter {chapter_number}: {escaped_topic} | Viveka Dṛṣṭi</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:wght@400;700&family=Noto+Serif+Devanagari:wght@400;600&family=Noto+Serif:wght@400;600;700&family=Vollkorn:wght@400;500&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/advaita/assets/css/site.css">
  <link rel="stylesheet" href="/advaita/assets/css/bhagavad-gita.css?v=20261014-c10-reader-sizing-1">
  <link rel="stylesheet" href="/advaita/assets/css/gita-bhavishya-exact.css?v=20261014-c10-reader-sizing-1">
</head>
<body class="post-page gita-page">
  <header class="site-header"><div class="nav-wrap"><a class="brand" href="/advaita/">Viveka Dṛṣṭi</a><nav class="site-nav" aria-label="Primary navigation"><a href="/advaita/">Home</a><a href="/advaita/pages/bhagavatam-with-sridhara-bhasya/">Śrīmad Bhāgavatam</a></nav></div></header>
  <main class="site-main"><article class="article-shell"><div class="article-body"><div class="gita-content" data-bhagavatam-reader data-canto="{canto_number}" data-chapter="{chapter_number}" data-chapter-title="{escaped_attribute}" data-manifest="/advaita/assets/data/bhagavatam-sridhara-reader-manifest.json?v=20261003-direct-translation-2">
    <header class="gita-hero"><p class="eyebrow">Śrīmad Bhāgavatam — Śrīdhara Bhāṣya</p><h1>Canto {canto_number}, Chapter {chapter_number}: {escaped_topic}</h1><p class="subtitle" data-bhagavatam-chapter-title>{escaped_topic}</p></header>
    <nav data-bhagavatam-chapters aria-label="Chapter navigation"></nav>
    <div data-bhagavatam-host></div>
  </div></div></article></main>
  <footer class="site-footer"><p>Viveka Dṛṣṭi</p></footer>
  <script src="/advaita/assets/js/site.js?v=20261120-hide-devanagari-1"></script>
  <script src="/advaita/assets/js/bhagavatam-sridhara-reader.js?v=20261104-coverage-status-1"></script>
  <script src="/advaita/assets/js/bhagavatam-sridhara-clarity.js?v=20261014-c10-word-for-word-audit-1"></script>
  <script src="/advaita/assets/js/gita-bhavishya-exact.js?v=20261014-c10-reader-sizing-1"></script>
</body>
</html>
'''
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(page, encoding="utf-8")
            created += 1
    return created

def version_scripture_assets(site: Path) -> None:
    """Give updated scripture assets fresh URLs so browsers load the new reader styles."""
    asset_paths = (
        "assets/js/bhagavad-gita.js",
        "assets/js/bhagavatam-sridhara-reader.js",
        "assets/css/home-library.css",
        "assets/css/site.css",
        "assets/css/gita-bhavishya-exact.css",
        "assets/css/bhavishya-reader.css",
        "assets/css/mmk-reader.css",
        "assets/css/shankara-reader-standard.css",
        "assets/css/puranas/current/vishnu-purana-chapter-reader.css",
    )
    version = "20261224-firehymn-reader-1"
    for page in site.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        updated = text
        for path in asset_paths:
            url = "/advaita/" + path
            pattern = re.escape(url) + r"(?:\?v=[^\"'\s>]*)?"
            updated = re.sub(pattern, url + "?v=" + version, updated)
        if updated != text:
            page.write_text(updated, encoding="utf-8")


def main():
    if any((ROOT / name).exists() or (ROOT / name).is_symlink() for name in ("site", "tools")):
        raise RuntimeError("Build in a fresh checkout; existing site/tools will not be overwritten.")
    with TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)
        site, tools = stage / "site", stage / "tools"
        seen = set()
        for source, prefix in MOUNTS:
            for file in sorted((ROOT / source).rglob("*")):
                if file.is_symlink():
                    raise RuntimeError(f"Unexpected source symlink: {file}")
                if not file.is_file() or file in seen:
                    continue
                seen.add(file)
                relative = file.relative_to(ROOT / source).as_posix()
                if relative.endswith(".page.html"):
                    relative = relative[:-10] + "/index.html"
                target = site / prefix / relative
                if target.exists():
                    raise RuntimeError(f"Duplicate public path: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                copy2(file, target)
        copytree(ROOT / "Code/Checks", tools / "scripts/site-checks")
        copytree(ROOT / "Code/Maintenance", tools / "scripts/content-maintenance")
        copy2(ROOT / "Code/article-content-audit.json", tools)
        copy2(ROOT / "Code/tools.gitignore", tools / ".gitignore")
        generated_chapters = generate_bhagavatam_chapter_pages(site)
        version_scripture_assets(site)
        print(f"Assembled {len(seen)} public files and generated {generated_chapters} Bhāgavatam chapter routes.")
        site.rename(ROOT / "site")
        tools.rename(ROOT / "tools")

if __name__ == "__main__":
    main()

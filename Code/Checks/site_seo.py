#!/usr/bin/env python3
"""Add crawlable page metadata and rebuild the sitemap before GitHub Pages deploys."""
from __future__ import annotations

from collections import Counter
from html import escape, unescape
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse
import csv
import json
import re

HTML_OPEN = re.compile(r"<html\b[^>]*>", re.IGNORECASE)
HEAD_OPEN = re.compile(r"<head\b[^>]*>", re.IGNORECASE)
HEAD_CLOSE = re.compile(r"</head\s*>", re.IGNORECASE)
BODY = re.compile(r"<body\b[^>]*>([\s\S]*?)</body\s*>", re.IGNORECASE)
TITLE = re.compile(r"<title\b[^>]*>([\s\S]*?)</title\s*>", re.IGNORECASE)
META_TAG = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
LINK_TAG = re.compile(r"<link\b[^>]*>", re.IGNORECASE)
ATTR = re.compile(r"""([^\s=/>]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""")
JSON_LD = re.compile(
    r"""<script\b(?=[^>]*\bid=["']viveka-seo-jsonld["'])[^>]*>[\s\S]*?</script\s*>""",
    re.IGNORECASE,
)
H1 = re.compile(r"<h1\b[^>]*>([\s\S]*?)</h1\s*>", re.IGNORECASE)
PARAGRAPH = re.compile(r"<p\b[^>]*>([\s\S]*?)</p\s*>", re.IGNORECASE)
ROBOTS_NO_INDEX = re.compile(r"(?:^|[\s,])noindex(?:$|[\s,])", re.IGNORECASE)
GENERIC_HEADING = re.compile(
    r"^(?:chapter|book|part|canto|verse|text)\s+(?:\d+|[ivxlcdm]+)$",
    re.IGNORECASE,
)
SITE_NAME = "Vivekadrishti"
HOME_TITLE = "Hindu Scriptures, Dharma & Philosophy | Vivekadrishti"
HOME_DESCRIPTION = (
    "Read Sanskrit Hindu scriptures, Advaita Vedānta texts, Purāṇas, English translations, "
    "verse-by-verse word meanings, philosophy, and Indological research."
)


def attributes(tag: str) -> dict[str, str]:
    return {
        match.group(1).casefold(): unescape(next(value for value in match.groups()[1:] if value is not None))
        for match in ATTR.finditer(tag)
    }


def plain_text(markup: str) -> str:
    markup = re.sub(
        r"(?is)<(script|style|noscript|svg|nav|button|template)\b[^>]*>[\s\S]*?</\1\s*>",
        " ",
        markup,
    )
    markup = re.sub(r"(?s)<[^>]+>", " ", markup)
    return re.sub(r"\s+", " ", unescape(markup)).strip()


def page_text(content: str) -> tuple[str, str]:
    body = BODY.search(content)
    body_markup = body.group(1) if body else content
    headings = [plain_text(match.group(1)) for match in H1.finditer(body_markup)]
    heading = next((item for item in headings if item), "")
    body_without_chrome = re.sub(
        r"(?is)<(nav|footer|script|style|noscript|svg|template)\b[^>]*>[\s\S]*?</\1\s*>",
        " ",
        body_markup,
    )
    paragraphs = [
        plain_text(match.group(1))
        for match in PARAGRAPH.finditer(body_without_chrome)
    ]
    excerpt = next((item for item in paragraphs if len(item) >= 45), "")
    return heading, excerpt


def get_meta(content: str, key_type: str, key: str) -> str:
    for match in META_TAG.finditer(content):
        attrs = attributes(match.group(0))
        if attrs.get(key_type, "").casefold() == key.casefold():
            return attrs.get("content", "").strip()
    return ""


def insert_in_head(content: str, tag: str) -> str:
    close = HEAD_CLOSE.search(content)
    if close:
        return content[:close.start()] + "  " + tag + "\n" + content[close.start():]
    opening = HEAD_OPEN.search(content)
    if opening:
        return content[:opening.end()] + "\n  " + tag + content[opening.end():]
    html_open = HTML_OPEN.search(content)
    if html_open:
        return content[:html_open.end()] + "\n<head>\n  " + tag + "\n</head>\n" + content[html_open.end():]
    return content


def set_title(content: str, value: str) -> str:
    tag = "<title>" + escape(value, quote=False) + "</title>"
    found = False

    def replace(match: re.Match[str]) -> str:
        nonlocal found
        if found:
            return ""
        found = True
        return tag

    updated = TITLE.sub(replace, content)
    return updated if found else insert_in_head(updated, tag)


def set_meta(content: str, key_type: str, key: str, value: str) -> str:
    tag = f'<meta {key_type}="{escape(key, quote=True)}" content="{escape(value, quote=True)}">'
    found = False

    def replace(match: re.Match[str]) -> str:
        nonlocal found
        if attributes(match.group(0)).get(key_type, "").casefold() != key.casefold():
            return match.group(0)
        if found:
            return ""
        found = True
        return tag

    updated = META_TAG.sub(replace, content)
    return updated if found else insert_in_head(updated, tag)


def set_canonical(content: str, url: str) -> str:
    tag = f'<link rel="canonical" href="{escape(url, quote=True)}">'
    found = False

    def replace(match: re.Match[str]) -> str:
        nonlocal found
        rel = attributes(match.group(0)).get("rel", "").casefold().split()
        if "canonical" not in rel:
            return match.group(0)
        if found:
            return ""
        found = True
        return tag

    updated = LINK_TAG.sub(replace, content)
    return updated if found else insert_in_head(updated, tag)


def remove_canonical(content: str) -> str:
    def replace(match: re.Match[str]) -> str:
        if "canonical" in attributes(match.group(0)).get("rel", "").casefold().split():
            return ""
        return match.group(0)

    return LINK_TAG.sub(replace, content)


def ensure_language(content: str) -> str:
    match = HTML_OPEN.search(content)
    if not match or attributes(match.group(0)).get("lang"):
        return content
    tag = match.group(0)
    updated = tag[:-1] + ' lang="en">'
    return content[:match.start()] + updated + content[match.end():]


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def humanize_path(relative: str) -> str:
    route = relative
    if route.endswith("/index.html"):
        route = route[:-len("/index.html")]
    elif route == "index.html":
        route = ""
    elif route.endswith(".html"):
        route = route[:-len(".html")]
    pieces = route.split("/")
    if pieces and pieces[0] in {"articles", "books", "pages"}:
        pieces = pieces[1:]
    text = " ".join(pieces).replace("_", "-")
    text = re.sub(r"(?i)-chapter-(\d+)", r" Chapter \1", text)
    text = re.sub(r"(?i)-canto-(\d+)", r" Canto \1", text)
    text = re.sub(r"(?i)-book-(\d+)", r" Book \1", text)
    text = re.sub(r"(?i)-part-(\d+)", r" Part \1", text)
    text = text.replace("-", " ").replace("/", " ")
    return re.sub(r"\s+", " ", text).strip().title() or "विवेकदृष्टिः"


def with_brand(value: str) -> str:
    if re.search(r"viveka(?:d|\s|\s*dṛṣṭi)|विवेकदृष्टि", value, re.IGNORECASE):
        return value
    return value + " | Vivekadrishti"


def trim_description(value: str, limit: int = 160) -> str:
    value = re.sub(r"\s+", " ", value).strip(" \t\r\n.-")
    if len(value) <= limit:
        return value
    boundary = value.rfind(" ", 0, limit - 1)
    if boundary < limit // 2:
        boundary = limit - 1
    return value[:boundary].rstrip(" ,;:—-") + "…"


def base_url_for(repository: str) -> str:
    owner, separator, name = repository.partition("/")
    if not separator or not owner or not name:
        raise RuntimeError(f"Invalid GitHub repository: {repository!r}")
    host = owner.casefold() + ".github.io"
    if name.casefold() == host:
        return "https://" + host
    return "https://" + host + "/" + quote(name, safe="-._~")


def url_for_page(relative: str, base_url: str) -> str:
    encoded = quote(relative, safe="/-._~")
    if relative == "index.html":
        route = "/"
    elif relative.endswith("/index.html"):
        route = "/" + encoded[:-len("index.html")]
    else:
        route = "/" + encoded
    return base_url.rstrip("/") + route


def is_forced_noindex(relative: str) -> bool:
    lower = relative.casefold()
    basename = lower.rsplit("/", 1)[-1]
    private_page = re.compile(
        r"(?:^|[-_])(?:draft|preview|test|temp|tmp|rebuild)(?:$|[-_])",
        re.IGNORECASE,
    )
    return (
        lower == "404.html"
        or lower == "search/index.html"
        or lower.startswith("assets/templates/")
        or basename == "source.html"
        or basename.startswith("source-")
        or basename in {"book-contents.html", "book-chapter.html"}
        or (lower.startswith("articles/varna-vicara/") and basename != "index.html")
        or any(private_page.search(part) for part in lower.split("/"))
    )


def is_full_document(content: str) -> bool:
    return bool(HTML_OPEN.search(content) and HEAD_OPEN.search(content) and BODY.search(content))



# Curated search intent for major entry pages; spelling is deliberately accessible
# to English-language searchers while the original IAST/Sanskrit remains in the text.
CURATED_SEO = {
    "index.html": ("Hindu Scriptures, Dharma & Philosophy | Vivekadrishti", "Explore Hindu scriptures in Sanskrit and English, Bhagavad Gita, Puranas, Advaita Vedanta, scriptural studies of dharma, and Sanskrit learning resources."),
    "articles/hinduism-on-women/index.html": ("Women in Hinduism: Marriage, Rights and Stri Dharma", "Explore Hindu scriptural teachings on women, marriage, remarriage, inheritance, education, religious practice and moksha, with Sanskrit sources."),
    "articles/varna-vicara/index.html": ("Varna in Hinduism: Birth, Qualities and Karma", "A textual inquiry into the Hindu varna system, birth, guna and karma, with Sanskrit citations and analysis of competing scriptural interpretations."),
    "articles/a-shashtric-lens-of-varna-part-one/index.html": ("Varna System in Hindu Scriptures: A Shastric Study", "Study the varna system through Hindu scriptures, including birth, qualities, changes in varna and traditional interpretations in Sadvarnarthaprakashini."),
    "articles/a-defence-of-the-manusmriti/index.html": ("A Defence of the Manusmriti: Scriptural Analysis", "Examine arguments concerning the Manusmriti, its authority, interpretations and criticisms, with references to Hindu scriptures and traditional sources."),
    "articles/meat-eating-in-hinduism-through-the-lens-of-shastra/index.html": ("Meat Eating in Hinduism: What Do Scriptures Say?", "A scriptural inquiry into meat eating in Hinduism, dietary rules and traditional interpretations, supported by Sanskrit citations and English translations."),
    "articles/a-case-for-the-scriptural-validity-of-the-agamas/index.html": ("Are the Agamas Valid Hindu Scriptures?", "Explore the scriptural authority of the Agamas and arguments for their validity within Hindu traditions, with textual references."),
    "articles/a-vaishnava-lens-on-vishnu-as-the-supreme-deity/index.html": ("Vishnu as the Supreme God: A Vaishnava Perspective", "Examine the Vaishnava case for Vishnu's supremacy through Hindu scriptures, Sanskrit quotations and traditional theological interpretation."),
    "articles/a-shaiva-lens-on-shiva-as-the-supreme-deity/index.html": ("Shiva as the Supreme God: A Shaiva Perspective", "Explore the Shaiva case for Shiva's supremacy through Hindu scriptural citations and traditional theological arguments."),
    "articles/practical-guide-to-learning-sanskrit/index.html": ("How to Learn Sanskrit: A Practical Study Guide", "Learn how to study Sanskrit in three stages, from pronunciation and conversation to grammar, vocabulary, prosody and reading Sanskrit literature."),
    "articles/scripture/index.html": ("Hindu Scriptures List: Upanishads, Puranas and Itihasa", "Browse a structured index of Hindu scriptures, including the Upanishads, Puranas, Ramayana and Mahabharata."),
    "pages/bhagavad-gita/index.html": ("Bhagavad Gita in Sanskrit and English with Commentary", "Explore Bhagavad Gita chapters with original Sanskrit verses, English translations, word meanings and Sridhara Svami's commentary."),
    "pages/vishnu-purana/index.html": ("Vishnu Purana: Sanskrit, English Translation & Commentary", "Browse Vishnu Purana books and chapters in Sanskrit and English, including transliteration, word meanings and Sridhara's commentary where available."),
    "pages/bhagavatam-with-sridhara-bhasya/index.html": ("Srimad Bhagavatam with Sridhara Svami Commentary", "Explore the Bhagavata Purana by canto, with Sanskrit verses and Sridhara Svami's Bhavarthabodhini commentary, including available English renderings."),
    "pages/bhavishya-purana/index.html": ("Bhavishya Purana: Sanskrit Text and English Translation", "Browse the Bhavishya Purana by parvan and chapter, with Sanskrit text and available English translations."),
    "pages/purana-library/index.html": ("Hindu Puranas: Texts, Translations and Commentary", "Browse the Purana library, including Vishnu Purana, Bhagavata Purana and Bhavishya Purana, with links to their texts and translations."),
    "books/adi-shankaracharya/index.html": ("Advaita Vedanta Texts: Adi Shankaracharya and Other Authors", "Browse Advaita Vedanta works, Sanskrit texts, translations and study editions, including works attributed to Adi Shankaracharya and later authors."),
    "books/adi-shankaracharya/stotrams/index.html": ("Adi Shankaracharya Stotras and Advaita Hymns", "Explore Sanskrit stotras and devotional hymns in the Advaita tradition, with linked reading editions."),
    "pages/introduction-to-hinduism/index.html": ("Introduction to Hinduism: Scriptures, Dharma and Theology", "Start exploring Hindu scriptures, dharma, theology and traditional literature through the Vivekadrishti library."),
    "pages/introduction-to-eastern-philosophy/index.html": ("Introduction to Eastern Philosophy", "Explore Indian and Eastern philosophy through traditional texts, philosophical traditions and linked reading resources."),
    "articles/mulamadhyamakakarika-with-chandrakirti/index.html": ("Mulamadhyamakakarika with Chandrakirti Commentary", "Read Nagarjuna's Mulamadhyamakakarika with English verse translations and Chandrakirti's commentary, organised by chapter and verse."),
    "pages/indology/index.html": ("Indology Research: Indian History, Texts and Archaeogenetics", "Explore research on Indian history, textual references, Purana studies, archaeology and population genetics."),
    "articles/purana-analysis/index.html": ("Purana Attestation Heatmap: Textual Research", "Explore the Purana attestation heatmap and its textual research into Puranic sources and references."),
    "articles/on-the-lack-of-steppe-ancestry-and-haplogroups-in-ancient-iranians/index.html": ("Steppe Ancestry and Haplogroups in Ancient Iranians", "Read an analysis of ancient Iranian ancestry and haplogroups, with references to population-genetic research."),
    "articles/compilation-of-peer-reviewed-citations-against-aryan-migration-theory/index.html": ("Aryan Migration Theory: A Collection of Critical Research", "Explore a compilation of peer-reviewed research cited in arguments against Aryan migration theory, with references to the underlying studies."),
    "articles/index.html": ("Hinduism Articles: Dharma, Scripture and Philosophy", "Browse Hindu scriptural studies, philosophical articles and research published in the Vivekadrishti library."),
}

def chapter_topic(content: str, heading: str = "") -> str:
    """Return an explicit chapter subtitle or a named topic from its H1."""
    for match in re.finditer(r"<p\b([^>]*)>([\s\S]*?)</p\s*>", content, re.IGNORECASE):
        tag = "<p" + match.group(1) + ">"
        if "subtitle" in attributes(tag).get("class", "").casefold().split():
            topic = plain_text(match.group(2))
            if topic:
                return topic
    match = re.search(r"\bChapter\s+\d+\s*:\s*(.+)$", heading, re.IGNORECASE)
    if match:
        topic = match.group(1).strip(" .—–-")
        if topic and not GENERIC_HEADING.fullmatch(topic):
            return topic
    return ""


def short_topic(value: str, limit: int = 42) -> str:
    """Keep chapter topics readable in search titles without inventing new wording."""
    value = re.sub(r"\s+", " ", value).strip(" .;:—–-")
    if len(value) <= limit:
        return value
    # Keep a complete opening phrase when the source uses a long contents-style title.
    for separator in ("; ", ". ", ": "):
        boundary = value.find(separator)
        if 12 <= boundary <= limit:
            return value[:boundary].rstrip(" ,;:—–-")
    boundary = value.rfind(" ", 0, limit + 1)
    if boundary >= limit // 2:
        return value[:boundary].rstrip(" ,;:—–-") + "…"
    return value[:limit].rstrip(" ,;:—–-") + "…"


def search_metadata(relative: str, content: str, current: str, heading: str = "") -> tuple[str, str] | None:
    if relative in CURATED_SEO:
        title, desc = CURATED_SEO[relative]
        return with_brand(title), desc
    topic = chapter_topic(content, heading)
    # Match the actual canonical routes, not an inferred chapter count.
    match = re.fullmatch(r"articles/bhagavad-gita-chapter-(\d+)/index\.html", relative)
    if match:
        n = int(match[1])
        if topic:
            return with_brand(f"Bhagavad Gita Chapter {n}: {short_topic(topic)}"), (
                f"Read Bhagavad Gita Chapter {n}: {topic}. Sanskrit verses, English translation, "
                "word meanings and Śrīdhara Svāmī's commentary."
            )
        return with_brand(f"Bhagavad Gita Chapter {n}: Sanskrit, English & Commentary"), (
            f"Read Bhagavad Gita Chapter {n} with Sanskrit verses, English translation, transliteration, word meanings and Sridhara Svami's commentary."
        )
    match = re.fullmatch(r"articles/vishnu-purana-book-(\d+)-chapter-(\d+)/index\.html", relative)
    if match:
        book, chapter = map(int, match.groups())
        if topic:
            return with_brand(f"Vishnu Purana {book}.{chapter}: {short_topic(topic)}"), (
                f"Read Viṣṇu Purāṇa Book {book}, Chapter {chapter}: {topic}. "
                "Sanskrit verses, English translation and Śrīdhara Bhāṣya."
            )
        return with_brand(f"Vishnu Purana Book {book}, Chapter {chapter}: English Translation"), (
            f"Read Vishnu Purana Book {book}, Chapter {chapter} in Sanskrit and English. "
            + (current if current else "Explore the text and linked study resources.")
        )
    match = re.fullmatch(r"articles/bhavishya-purana-(.+)-chapter-(\d+)/index\.html", relative)
    if match:
        parvan = match[1].replace("-", " ").title()
        n = int(match[2])
        if topic:
            return with_brand(f"Bhavishya Purana {parvan} Chapter {n}: {short_topic(topic)}"), (
                f"Read Bhaviṣya Purāṇa {parvan}, Chapter {n}: {topic}. "
                "Sanskrit text and available English translation."
            )
        return with_brand(f"Bhavishya Purana {parvan}, Chapter {n}"), (
            f"Read Bhavishya Purana {parvan}, Chapter {n}. "
            + (current or "Explore the Sanskrit text and available English translation.")
        )
    match = re.fullmatch(r"articles/srimad-bhagavatam-canto-(\d+)-chapter-(\d+)-sridhara-svami/index\.html", relative)
    if match:
        canto, chapter = map(int, match.groups())
        if topic:
            return with_brand(f"Srimad Bhagavatam Canto {canto}, Chapter {chapter}: {short_topic(topic)}"), (
                f"Read Śrīmad-Bhāgavatam Canto {canto}, Chapter {chapter}: {topic}. "
                "Sanskrit verses, English translation and Śrīdhara Svāmī's commentary."
            )
        return with_brand(f"Srimad Bhagavatam Canto {canto}, Chapter {chapter}: Sridhara Commentary"), (
            f"Read Śrīmad-Bhāgavatam Canto {canto}, Chapter {chapter} with Sanskrit verses, English translation and commentary."
        )
    match = re.fullmatch(r"articles/srimad-bhagavatam-canto-(\d+)-sridhara-svami/index\.html", relative)
    if match:
        n = int(match[1])
        return with_brand(f"Srimad Bhagavatam Canto {n}: Chapter Index & Sridhara Commentary"), (
            f"Browse the chapters of Śrīmad-Bhāgavatam Canto {n}, with Sanskrit verses, English translations and Śrīdhara Svāmī's commentary."
        )
    match = re.fullmatch(r"articles/mulamadhyamakakarika-with-chandrakirti/chapter-\d+/(\d+\.\d+)\.html", relative)
    if match:
        verse = match[1]
        return with_brand(f"Mulamadhyamakakarika {verse}: Chandrakirti Commentary"), (
            f"Read Nagarjuna's Mulamadhyamakakarika verse {verse} in English with Candrakirti's commentary."
        )
    match = re.fullmatch(r"articles/mulamadhyamakakarika-with-chandrakirti/chapter-(\d+)\.html", relative)
    if match:
        n = int(match[1])
        return with_brand(f"Mulamadhyamakakarika Chapter {n}: Text and Commentary"), (
            f"Explore Chapter {n} of Nagarjuna's Mulamadhyamakakarika with English verse translations and Candrakirti's commentary."
        )
    return None


def set_site_icon(content: str, base_url: str) -> str:
    # Static HTML declaration is available even if JavaScript never executes.
    def replace(match: re.Match[str]) -> str:
        rel = attributes(match.group(0)).get("rel", "").casefold().split()
        return "" if "icon" in rel else match.group(0)
    content = LINK_TAG.sub(replace, content)
    return insert_in_head(content, f'<link rel="icon" type="image/svg+xml" sizes="any" href="{escape(base_url + "/favicon.svg", quote=True)}">')


def prepare_site_seo(site: Path, repository: str) -> tuple[int, int]:
    """Prepare every full HTML page and replace sitemap.xml with canonical public routes."""
    base_url = base_url_for(repository)
    pages: list[dict[str, object]] = []

    for path in sorted(site.rglob("*.html")):
        relative = path.relative_to(site).as_posix()
        content = path.read_text(encoding="utf-8")
        if '<meta name="legacy-pages-redirect" content="true">' in content:
            continue
        if not is_full_document(content):
            continue
        heading, excerpt = page_text(content)
        title_match = TITLE.search(content)
        title = plain_text(title_match.group(1)) if title_match else ""
        description = get_meta(content, "name", "description")
        robots = get_meta(content, "name", "robots")
        pages.append({
            "path": path,
            "relative": relative,
            "content": content,
            "heading": heading,
            "excerpt": excerpt,
            "title": title,
            "description": description,
            "robots": robots,
        })

    if not pages:
        raise RuntimeError(f"No full HTML documents found under {site}")

    title_counts = Counter(normalize(str(page["title"])) for page in pages if page["title"])
    for page in pages:
        relative = str(page["relative"])
        current = str(page["title"])
        heading = str(page["heading"])
        curated = search_metadata(relative, str(page["content"]), str(page["description"]), heading)
        page["curated"] = curated
        if curated:
            title = curated[0]
        elif relative == "index.html":
            title = HOME_TITLE
        elif (
            not current
            or title_counts[normalize(current)] > 1
            or normalize(current) in {"home", "index", "chapter", "page"}
        ):
            label = heading if heading and not GENERIC_HEADING.fullmatch(heading) else humanize_path(relative)
            title = with_brand(label)
        else:
            title = with_brand(current)
        page["title"] = title

    used_titles: set[str] = set()
    for page in pages:
        title = str(page["title"])
        if normalize(title) in used_titles:
            relative = str(page["relative"])
            title = with_brand(humanize_path(relative))
            if normalize(title) in used_titles:
                title = with_brand(humanize_path(relative) + " — " + relative)
            page["title"] = title
        used_titles.add(normalize(title))

    description_counts = Counter(
        normalize(str(page["description"]))
        for page in pages
        if page["description"]
    )
    used_descriptions: set[str] = set()
    for page in pages:
        relative = str(page["relative"])
        title = str(page["title"])
        current = str(page["description"])
        excerpt = str(page["excerpt"])
        if page.get("curated"):
            description = page["curated"][1]
        elif relative == "index.html":
            description = HOME_DESCRIPTION
        elif current and description_counts[normalize(current)] == 1:
            description = current
        elif excerpt:
            description = title + ". " + excerpt
        elif current:
            description = title + ". " + current
        else:
            description = (
                title
                + ". Explore the Sanskrit text, translation, commentary, and linked study material "
                "available on this page."
            )
        description = trim_description(description)
        if normalize(description) in used_descriptions:
            fallback = excerpt or current or "Read this page in the Viveka Dṛṣṭi library."
            description = trim_description(title + ". " + fallback)
        if normalize(description) in used_descriptions:
            description = trim_description(title + " — " + relative + ". " + (excerpt or current))
        page["description"] = description
        used_descriptions.add(normalize(description))

    changed_pages = 0
    sitemap_urls: list[str] = []
    audit_rows: list[dict[str, object]] = []

    for page in pages:
        path = page["path"]
        relative = str(page["relative"])
        content = ensure_language(str(page["content"]))
        title = str(page["title"])
        description = str(page["description"])
        page_url = url_for_page(relative, base_url)
        robots = str(page["robots"])
        forced_noindex = is_forced_noindex(relative)
        # Redirect aliases must name their destination, never themselves, as canonical.
        redirect_url = ""
        for tag in META_TAG.finditer(content):
            attrs = attributes(tag.group(0))
            if attrs.get("http-equiv", "").casefold() == "refresh":
                match = re.search(r"(?:^|;)\s*url\s*=\s*(.+)$", attrs.get("content", ""), re.I)
                if match:
                    candidate = urljoin(page_url, match.group(1).strip(" \"'"))
                    parsed = urlparse(candidate)
                    if parsed.netloc == urlparse(base_url).netloc:
                        redirect_url = candidate.split("#", 1)[0]
        noindex = forced_noindex or bool(redirect_url) or bool(ROBOTS_NO_INDEX.search(robots))
        audit_rows.append({"url": page_url, "indexable": not noindex, "reason": "redirect" if redirect_url else "excluded utility or duplicate" if noindex else "canonical content", "title": title, "title_length": len(title), "description": description, "description_length": len(description), "metadata_source": "curated or route-specific" if page.get("curated") else "existing metadata or content fallback", "canonical": redirect_url or ("" if noindex else page_url)})

        content = set_site_icon(content, base_url)
        # Optional analytics on actual reading pages, not redirect aliases, source
        # files, templates or the search utility. Load Google only after consent.
        if not noindex or relative == "books/adi-shankaracharya/book-chapter.html":
            content = insert_in_head(content, '<script defer id="vd-analytics" src="' + escape(urlparse(base_url).path.rstrip('/') + '/assets/js/analytics-consent.js?v=20261216-1', quote=True) + '" data-measurement-id="G-FH734CL0CY"></script>')

        content = set_title(content, title)
        content = set_meta(content, "name", "description", description)
        content = set_meta(content, "property", "og:site_name", SITE_NAME)
        content = set_meta(content, "property", "og:type", "article" if relative.startswith("articles/") else "website")
        content = set_meta(content, "property", "og:title", title)
        content = set_meta(content, "property", "og:description", description)
        content = set_meta(content, "property", "og:url", redirect_url or page_url)
        content = set_meta(content, "name", "twitter:card", "summary")
        content = set_meta(content, "name", "twitter:title", title)
        content = set_meta(content, "name", "twitter:description", description)

        if noindex:
            content = set_meta(content, "name", "robots", "noindex,follow")
            content = set_canonical(content, redirect_url) if redirect_url else remove_canonical(content)
            content = JSON_LD.sub("", content)
        else:
            content = set_canonical(content, page_url)
            sitemap_urls.append(page_url)
            language_match = HTML_OPEN.search(content)
            language = attributes(language_match.group(0)).get("lang", "en") if language_match else "en"
            schema: dict[str, object]
            if relative == "index.html":
                schema = {
                    "@context": "https://schema.org",
                    "@type": "WebSite",
                    "name": SITE_NAME,
                    "alternateName": ["Viveka Dṛṣṭi", "Vivekadrishti", "विवेकदृष्टिः"],
                    "url": base_url + "/",
                    "inLanguage": language,
                }
            else:
                schema = {
                    "@context": "https://schema.org",
                    "@type": "WebPage",
                    "@id": page_url + "#webpage",
                    "url": page_url,
                    "name": title,
                    "description": description,
                    "inLanguage": language,
                    "isPartOf": {
                        "@type": "WebSite",
                        "name": SITE_NAME,
                        "url": base_url + "/",
                    },
                }
                article = relative.startswith("articles/") and 'data-article-standard="1"' in content and relative != "articles/scripture/index.html"
                graph = [schema]
                if article:
                    article_schema = {
                        "@type": "Article", "@id": page_url + "#article",
                        "headline": str(page["heading"]) or title,
                        "url": page_url, "description": description,
                        "inLanguage": language,
                        "mainEntityOfPage": {"@id": page_url + "#webpage"},
                    }
                    schema["mainEntity"] = {"@id": page_url + "#article"}
                    author = get_meta(content, "name", "author")
                    if author:
                        article_schema["author"] = {"@type": "Person", "name": author}
                    image_tag = re.search(r"<img\b[^>]*>", content, re.IGNORECASE)
                    if image_tag:
                        image_attrs = attributes(image_tag.group(0))
                        image_url = urljoin(page_url, image_attrs.get("src", ""))
                        if image_attrs.get("src") and urlparse(image_url).netloc == urlparse(base_url).netloc:
                            article_schema["image"] = [image_url]
                            content = set_meta(content, "property", "og:image", image_url)
                            content = set_meta(content, "property", "og:image:alt", image_attrs.get("alt", ""))
                            content = set_meta(content, "name", "twitter:card", "summary_large_image")
                    graph.append(article_schema)
                crumbs = [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": base_url + "/"},
                    {"@type": "ListItem", "position": 2, "name": str(page["heading"]) or title, "item": page_url},
                ]
                breadcrumb = {"@type": "BreadcrumbList", "@id": page_url + "#breadcrumb", "itemListElement": crumbs}
                schema["breadcrumb"] = {"@id": page_url + "#breadcrumb"}
                schema = {"@context": "https://schema.org", "@graph": graph + [breadcrumb]}
            json_ld = json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
            script = '<script type="application/ld+json" id="viveka-seo-jsonld">' + json_ld + "</script>"
            if JSON_LD.search(content):
                content = JSON_LD.sub(lambda _match: script, content, count=1)
            else:
                content = insert_in_head(content, script)

        if content != str(page["content"]):
            path.write_text(content, encoding="utf-8")
            changed_pages += 1

    sitemap_urls = sorted(set(sitemap_urls))
    if not sitemap_urls:
        raise RuntimeError("SEO preparation produced an empty sitemap")
    sitemap = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    sitemap.extend("  <url><loc>" + escape(url) + "</loc></url>" for url in sitemap_urls)
    sitemap.append("</urlset>")
    sitemap_content = "\n".join(sitemap) + "\n"
    sitemap_path = site / "sitemap.xml"
    if not sitemap_path.exists() or sitemap_path.read_text(encoding="utf-8") != sitemap_content:
        sitemap_path.write_text(sitemap_content, encoding="utf-8")

    # Keep audit data in the CI workspace, outside the public website.
    with (site.parent / "seo-audit.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(audit_rows[0]))
        writer.writeheader()
        writer.writerows(audit_rows)
    indexed_count = sum(bool(row["indexable"]) for row in audit_rows)
    print(f"SEO audit: {len(audit_rows)} full documents; {indexed_count} indexable.")
    return changed_pages, len(sitemap_urls)


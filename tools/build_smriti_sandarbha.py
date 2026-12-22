#!/usr/bin/env python3
"""Build the one-volume English Smriti Sandarbha working edition.

The original six Internet Archive OCR files are fetched at build time. Where
Pramana supplies an English passage rendering, that is used; remaining ranges
are translated from the Devanagari OCR in small requests to Google's public
translation endpoint. The build intentionally keeps the book itself free of
editorial notes.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import requests
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "work" / "source_texts"
CACHE_DIR = ROOT / ".cache" / "smriti-translations"
OUTPUT_DIR = ROOT / "output" / "pdf"
OUTPUT = OUTPUT_DIR / "Smriti_Sandarbha_English_Translation.pdf"
ART_B64 = ROOT / "assets" / "cover-art-parasara.webp.b64"
FONT_REG_B64 = ROOT / "assets" / "cormorant-regular.ttf.b64"
FONT_BOLD_B64 = ROOT / "assets" / "cormorant-bold.ttf.b64"
ART = OUTPUT_DIR / "cover-art.webp"
FONT_REG = OUTPUT_DIR / "Cormorant-Regular.ttf"
FONT_BOLD = OUTPUT_DIR / "Cormorant-Bold.ttf"

PAGE_W, PAGE_H = 6.0 * inch, 9.0 * inch
CREAM = colors.HexColor("#F7F1E8")
PAPER = colors.HexColor("#FFFFFF")
INK = colors.HexColor("#191919")
TERRA = colors.HexColor("#C95836")
GOLD = colors.HexColor("#B89A5A")
TEAL = colors.HexColor("#0D3038")
MUTED = colors.HexColor("#6D6A65")

IA_FILES = [
    "Smriti Sandarbha Part 1 - Gurumandal Series 1952_djvu.txt",
    "Smriti Sandarbha Part 2 - Gurumandal Series 1952_djvu.txt",
    "Smriti Sandarbha Part 3 - Gurumandal Series 1952_djvu.txt",
    "Smriti Sandarbha Part 4 - Gurumandal Series 1953_djvu.txt",
    "Smriti Sandarbha Part 5 - Gurumandal Series 1955_djvu.txt",
    "Smriti Sandarbha Part 6 - Gurumandal Series 1957_djvu.txt",
]


@dataclass(frozen=True)
class Smriti:
    title: str
    volume: int
    first_line: int
    last_line: int
    api_path: str | None = None
    api_root: tuple[int, int] | None = None


# The printed text contains two independent versions in a few places. The
# combined Shankha-and-Likhita entry is intentionally kept as its own section.
SMRITIS = [
    Smriti("Manu", 1, 3367, 11517, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (1, 13)),
    Smriti("Narada's Version of Manu", 1, 11518, 14262, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (14, 34)),
    Smriti("Atri", 1, 14339, 14473, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (35, 39)),
    Smriti("Atri Collection", 1, 14713, 16046, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (40, 40)),
    Smriti("First Vishnu Text", 1, 16047, 16382, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (41, 41)),
    Smriti("Vishnu", 1, 16383, 21308, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (42, 133)),
    Smriti("Samvarta", 1, 21309, 22009, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (134, 134)),
    Smriti("Daksha", 1, 22010, 22706, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (135, 139)),
    Smriti("Angiras", 1, 22707, 22921, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (140, 140)),
    Smriti("Shatatapa", 1, 22922, 23660, "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha", (141, 147)),
    Smriti("Parashara", 2, 2713, 4389, "in.niti.dharma.parasara"),
    Smriti("Great Parashara", 2, 4390, 13868, "in.niti.dharma.laghuvrddha.brhatparasara"),
    Smriti("Short Harita", 2, 13869, 14466, "in.niti.dharma.laghuvrddha.laghusmrti.laghuharitasmrti"),
    Smriti("Elder Harita", 2, 14528, 21969, "in.niti.dharma.laghuvrddha.harita"),
    Smriti("Yajnavalkya", 3, 2454, 5746, "in.niti.dharma.yajnavalkya"),
    Smriti("Katyayana", 3, 5752, 7379, "in.niti.dharma.uddhrta.katyayana"),
    Smriti("Apastamba", 3, 7413, 8014, "in.niti.dharma.upasmrti.sakhiya.apastamba"),
    Smriti("Short Shankha", 3, 8023, 8300, "in.niti.dharma.laghuvrddha.laghusmrti.laghusankha"),
    Smriti("Shankha", 3, 8301, 9558, "in.niti.dharma.upasmrti.sankhalikhita-works.sankhalikhita.sankha"),
    Smriti("Likhita", 3, 9559, 9956, "in.niti.dharma.upasmrti.sankhalikhita-works.sankhalikhita.likhita"),
    Smriti("Shankha and Likhita", 3, 8023, 9956, "in.niti.dharma.upasmrti.sankhalikhita-works.sankhalikhita"),
    Smriti("Vasishtha", 3, 9970, 12555),
    Smriti("Aushanas Collection", 3, 12564, 12714),
    Smriti("Aushanas", 3, 12720, 14645, "in.niti.dharma.upasmrti.usanas"),
    Smriti("Brihaspati", 3, 14656, 14883),
    Smriti("Short Vyasa", 3, 14884, 15282, "in.niti.dharma.laghuvrddha.laghusmrti.laghuvyasasmrti"),
    Smriti("Vyasa", 3, 15290, 16040, "in.niti.dharma.upasmrti.vyasa-works.vyasa"),
    Smriti("Devala", 3, 16131, 16298),
    Smriti("Prajapati", 3, 16450, 16945),
    Smriti("Short Ashvalayana", 3, 16979, 19571, "in.niti.dharma.laghuvrddha.laghusmrti.laghvasvalayanasmrti"),
    Smriti("Baudhayana", 3, 19572, 23868, "in.niti.dharma.upasmrti.sakhiya.baudhayana"),
    Smriti("Gautama", 4, 2337, 3657),
    Smriti("Elder Gautama", 4, 3658, 8825),
    Smriti("Yama", 4, 8837, 9104),
    Smriti("Short Yama", 4, 9195, 9403),
    Smriti("Great Yama", 4, 9444, 10015),
    Smriti("Aruna", 4, 10016, 10343),
    Smriti("Pulastya", 4, 10344, 10543, "in.niti.dharma.upasmrti.pulastya"),
    Smriti("Budha", 4, 10572, 10596),
    Smriti("Vasishtha, Second Text", 4, 10600, 13933),
    Smriti("Great Yoga Yajnavalkya", 4, 13934, 14164, "in.niti.dharma.laghuvrddha.brhatsmrti.brhadyogiyajnavalkyasmrti"),
    Smriti("Brahma's Yajnavalkya Collection", 4, 14165, 21230),
    Smriti("Kashyapa", 4, 21231, 21315, "in.niti.dharma.upasmrti.kasyapa"),
    Smriti("Vyaghrapada", 4, 21349, 22432, "in.niti.dharma.upasmrti.vyaghrapada"),
    Smriti("Kapila", 5, 2679, 5562, "in.niti.dharma.upasmrti.jabali-upasmrti.kapilasmrti"),
    Smriti("Vadhula", 5, 5973, 6234, "in.niti.dharma.upasmrti.sakhiya.vadhulasmrti"),
    Smriti("Vishvamitra", 5, 6266, 7900, "in.niti.dharma.upasmrti.visvamitra"),
    Smriti("Lohita", 5, 7901, 10060, "in.niti.dharma.upasmrti.lohita"),
    Smriti("Narayana", 5, 10061, 10752, "in.niti.dharma.upasmrti.narayana"),
    Smriti("Shandilya", 5, 10753, 12790, "in.niti.dharma.upasmrti.sandilya"),
    Smriti("Kanva", 5, 12791, 14916, "in.niti.dharma.uddhrta.kanvasmrti"),
    Smriti("Dalbhya", 5, 14917, 15380, "in.niti.dharma.upasmrti.dalbhya"),
    Smriti("Angirasa", 5, 15412, 19527, "in.niti.dharma.upasmrti.angiras-works.angiras"),
    Smriti("Bharadvaja", 5, 19528, 23694, "in.niti.dharma.upasmrti.sakhiya.bharadvaja"),
    Smriti("Markandeya", 6, 1130, 8628, "in.niti.dharma.upasmrti.markandeya"),
    Smriti("Laugakshi", 6, 8812, 15158, "in.niti.dharma.acara.ahnika.sakhiya.nityakarmavidhi"),
]

VOLUME_TITLES = {
    1: "Manu and the First Sages",
    2: "Parashara and Harita",
    3: "Yajnavalkya and the Law Schools",
    4: "The Later Sages",
    5: "The Law Books of the Sages",
    6: "The Final Compendium",
}

ORDINALS = [
    "प्रथमो", "प्रथम", "द्वितीयो", "द्वितीय", "तृतीयो", "तृतीय", "चतुर्थो", "चतुर्थ",
    "पञ्चमो", "पञ्चम", "षष्ठो", "षष्ठ", "सप्तमो", "सप्तम", "अष्टमो", "अष्टम",
    "नवमो", "नवम", "दशमो", "दशम", "एकादशो", "एकादश", "द्वादशो", "द्वादश",
    "त्रयोदशो", "त्रयोदश", "चतुर्दशो", "चतुर्दश", "पञ्चदशो", "पञ्चदश", "षोडशो", "षोडश",
    "सप्तदशो", "सप्तदश", "अष्टादशो", "अष्टादश", "एकोनविंशो", "विंशो", "एकविंशो", "द्वाविंशो",
    "त्रयोविंशो", "चतुर्विंशो", "पञ्चविंशो", "षड्विंशो", "सप्तविंशो", "अष्टाविंशो", "एकोनत्रिंशो", "त्रिंशो",
]

API_MT_PATHS = {
    "in.niti.dharma.parasara",
    "in.niti.dharma.yajnavalkya",
    "in.niti.dharma.uddhrta.katyayana",
    "in.niti.dharma.upasmrti.sakhiya.apastamba",
    "in.niti.dharma.upasmrti.sankhalikhita-works.sankhalikhita.sankh",
    "in.niti.dharma.upasmrti.sankhalikhita-works.sankhalikhita.sankha",
    "in.niti.dharma.upasmrti.sankhalikhita-works.sankhalikhita.likhita",
    "in.niti.dharma.upasmrti.samvarta",
    "in.niti.dharma.upasmrti.daksa",
    "in.niti.dharma.upasmrti.pulastya",
    "in.niti.dharma.upasmrti.kasyapa",
    "in.niti.dharma.upasmrti.vyaghrapada",
    "in.niti.dharma.upasmrti.visvamitra",
    "in.niti.dharma.upasmrti.vyasa-works.vyasa",
    "in.niti.dharma.upasmrti.usanas",
    "in.niti.dharma.upasmrti.angiras-works.angiras",
    "in.niti.dharma.laghuvrddha.laghusmrti.laghuvyasasmrti",
    "in.niti.dharma.upasmrti.sakhiya.vadhulasmrti",
    "in.niti.dharma.upasmrti.sakhiya.baudhayana",
    "in.niti.dharma.upasmrti.sakhiya.bharadvaja",
    "in.niti.dharma.upasmrti.narayana",
    "in.niti.dharma.upasmrti.lohita",
    "in.niti.dharma.upasmrti.dalbhya",
    "in.niti.dharma.upasmrti.jabali-upasmrti.kapilasmrti",
    "in.niti.dharma.upasmrti.markandeya",
    "in.niti.dharma.acara.ahnika.sakhiya.nityakarmavidhi",
}
API_CACHE: dict[tuple[str, bool], list[dict]] = {}
LAST_GOOGLE_REQUEST = 0.0
GOOGLE_REQUEST_INTERVAL = 1.2


def paced_google_request(session: requests.Session, method: str, url: str, **kwargs):
    global LAST_GOOGLE_REQUEST
    wait = GOOGLE_REQUEST_INTERVAL - (time.monotonic() - LAST_GOOGLE_REQUEST)
    if wait > 0:
        time.sleep(wait)
    LAST_GOOGLE_REQUEST = time.monotonic()
    return session.request(method, url, **kwargs)


def archive_download(name: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 200_000:
        return
    url = "https://archive.org/download/smriti-sandarbha-gurumandal-series/" + requests.utils.quote(name)
    r = requests.get(url, timeout=180)
    r.raise_for_status()
    if len(r.content) < 200_000:
        raise RuntimeError(f"Archive text unexpectedly short: {name} ({len(r.content)})")
    dest.write_bytes(r.content)


def decode_assets() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ART.write_bytes(base64.b64decode(ART_B64.read_text().strip()))
    FONT_REG.write_bytes(base64.b64decode(FONT_REG_B64.read_text().strip()))
    FONT_BOLD.write_bytes(base64.b64decode(FONT_BOLD_B64.read_text().strip()))
    pdfmetrics.registerFont(TTFont("Cormorant", str(FONT_REG)))
    pdfmetrics.registerFont(TTFont("Cormorant-Bold", str(FONT_BOLD)))
    pdfmetrics.registerFontFamily("Cormorant", normal="Cormorant", bold="Cormorant-Bold")


def fetch_segments(path: str, translated: bool = True) -> list[dict]:
    cache_key = (path, translated)
    if cache_key in API_CACHE:
        return API_CACHE[cache_key]
    api_path = path + "~en-mt" if translated else path
    base = "https://indike.org/pramana/api/segments/"
    result: list[dict] = []
    offset = 0
    session = requests.Session()
    while True:
        r = None
        for attempt in range(9):
            candidate = session.get(base + api_path, params={"offset": offset, "limit": 100}, timeout=90)
            if candidate.status_code == 404:
                API_CACHE[cache_key] = []
                return []
            if candidate.status_code in (429, 500, 502, 503, 504):
                delay = min(1.5 * (2 ** attempt), 45)
                print(f"Pramana rate limit/server response {candidate.status_code}; retrying in {delay:.1f}s", flush=True)
                time.sleep(delay)
                continue
            r = candidate
            break
        if r is None:
            raise RuntimeError(f"Pramana request failed after retries: {api_path} at {offset}")
        r.raise_for_status()
        page = r.json()
        segments = page.get("segments", [])
        if not segments:
            break
        result.extend(segments)
        offset += len(segments)
        total = page.get("total", offset)
        if offset >= total:
            break
        time.sleep(0.35)
    API_CACHE[cache_key] = result
    return result


def api_text(item: Smriti) -> str | None:
    if item.api_path is None:
        return None
    if item.api_path == "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha":
        segs = fetch_segments(item.api_path, translated=True)
        if not segs or item.api_root is None:
            return None
        lo, hi = item.api_root
        kept = []
        for s in segs:
            root = str(s.get("loc", "")).split(".", 1)[0]
            if root.isdigit() and lo <= int(root) <= hi and s.get("text"):
                kept.append(str(s["text"]))
        return "\n\n".join(kept) if kept else None
    if item.api_path not in API_MT_PATHS:
        return None
    segs = fetch_segments(item.api_path, translated=True)
    if not segs:
        return None
    text = "\n\n".join(str(s["text"]) for s in segs if s.get("text"))
    return text if len(text) > 200 else None


def deva_lines(item: Smriti, volume_lines: list[str]) -> list[str]:
    if item.last_line > len(volume_lines):
        raise RuntimeError(f"Range beyond source for {item.title}: {item.last_line}>{len(volume_lines)}")
    out = []
    for raw in volume_lines[item.first_line - 1 : item.last_line]:
        line = re.sub(r"\s+", " ", raw).strip()
        if not line or not re.search(r"[\u0900-\u097f]", line):
            continue
        # OCR page headers carry printed page numbers and a repeated Smriti title.
        if re.match(r"^[०-९0-9]{1,5}\s+.{0,60}स्मृत", line):
            continue
        if re.match(r"^[०-९0-9]{1,5}\s*[-–—]?$", line):
            continue
        if re.fullmatch(r"[०-९0-9\s|.\-]+", line):
            continue
        out.append(line)
    return out


def translate_chunk(text: str, session: requests.Session) -> str:
    url = "https://translate.googleapis.com/translate_a/single"
    alternate_url = "https://translate.google.com/translate_a/single"
    dictionary_url = "https://clients5.google.com/translate_a/t"
    # The Google Dictionary client used by Translate's browser extension has
    # continued serving requests after the older public gtx client is throttled.
    params = {"client": "dict-chrome-ex", "sl": "auto", "tl": "en", "dt": "t", "q": text}
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
        "Referer": "https://translate.google.com/",
    }
    last_error = None

    def split_and_translate() -> str:
        lines = text.splitlines()
        if len(lines) > 1:
            half = len(text) // 2
            cut = min(range(1, len(lines)), key=lambda n: abs(len("\n".join(lines[:n])) - half))
            left, right = "\n".join(lines[:cut]), "\n".join(lines[cut:])
        else:
            cut = len(text) // 2
            left, right = text[:cut], text[cut:]
        if not left or not right:
            raise RuntimeError("Could not split a rejected translation block")
        return " ".join((translate_chunk(left, session), translate_chunk(right, session))).strip()

    def decoded(response) -> str:
        data = response.json()
        if isinstance(data, dict):
            sentences = data.get("sentences", [])
            return "".join(str(item.get("trans", "")) for item in sentences if item.get("trans")).strip()
        if not isinstance(data, list) or not data:
            return ""

        def first_text(node) -> str:
            if isinstance(node, str):
                return node
            if isinstance(node, list):
                for part in node:
                    found = first_text(part)
                    if found:
                        return found
            return ""

        rows = data[0] if isinstance(data[0], list) else data
        return "".join(first_text(row) for row in rows if isinstance(row, list)).strip()

    def dictionary_fallback() -> str | None:
        routes = [
            (dictionary_url, {"client": "dict-chrome-ex", "sl": "sa", "tl": "en", "dt": "t", "q": text}),
            ("https://translate.googleapis.com/translate_a/t", {"client": "gtx", "sl": "sa", "tl": "en", "dt": "t", "q": text}),
            ("https://translate.google.com/translate_a/t", {"client": "gtx", "sl": "sa", "tl": "en", "dt": "t", "q": text}),
        ]
        for endpoint, route_params in routes:
            for method in ("POST", "GET"):
                try:
                    if method == "POST":
                        response = paced_google_request(session, method, endpoint, data=route_params, headers=headers, timeout=90)
                    else:
                        response = paced_google_request(session, method, endpoint, params=route_params, headers=headers, timeout=90)
                except requests.RequestException:
                    continue
                if response.status_code in (400, 405, 413, 414, 429) or response.status_code >= 400:
                    continue
                try:
                    translated = decoded(response)
                    if translated:
                        return translated
                except (ValueError, AttributeError, TypeError):
                    continue
        return None

    for attempt in range(8):
        try:
            response = paced_google_request(session, "POST", url, data=params, headers=headers, timeout=90)
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(min(2 ** attempt, 20))
            continue

        if response.status_code in (400, 405, 413, 414) and len(text) > 350:
            return split_and_translate()
        if response.status_code in (400, 405, 413, 414):
            try:
                response = paced_google_request(session, "GET", url, params=params, headers=headers, timeout=90)
            except requests.RequestException as exc:
                last_error = exc
                time.sleep(min(2 ** attempt, 20))
                continue

        if response.status_code in (400, 405, 413, 414):
            # Try the web host for blocks rejected by the API host, then split
            # the OCR line further if it still exceeds the gateway's limit.
            try:
                alternate = paced_google_request(session, "GET", alternate_url, params=params, headers=headers, timeout=90)
                if alternate.ok:
                    return decoded(alternate)
            except requests.RequestException:
                pass
            dictionary = dictionary_fallback()
            if dictionary:
                return dictionary
            if len(text) > 80:
                return split_and_translate()
            last_error = f"HTTP {response.status_code} from Google Translate"
            time.sleep(min(2 ** attempt, 20))
            continue

        if response.status_code == 429:
            last_error = "HTTP 429 from Google Translate"
            dictionary = dictionary_fallback()
            if dictionary:
                return dictionary
            try:
                alternate = paced_google_request(session, "GET", alternate_url, params=params, headers=headers, timeout=90)
                if alternate.ok:
                    return decoded(alternate)
            except requests.RequestException:
                pass
            try:
                delay = float(response.headers.get("Retry-After", ""))
            except ValueError:
                delay = min(4 * (2 ** attempt), 60)
            time.sleep(min(max(delay, 4), 90))
            continue
        if response.status_code in (500, 502, 503, 504):
            last_error = f"HTTP {response.status_code} from Google Translate"
            time.sleep(min(2 ** attempt, 30))
            continue
        if response.status_code >= 400:
            raise RuntimeError(f"Translation endpoint returned HTTP {response.status_code}: {response.text[:160]}")
        return decoded(response)
    raise RuntimeError(f"Translation request failed after retries: {last_error}")


def translate_sanskrit(lines: list[str], title: str) -> str:
    chunks: list[str] = []
    current: list[str] = []
    size = 0
    for line in lines:
        if len(line) > 4200:
            if current:
                chunks.append("\n".join(current))
                current, size = [], 0
            pieces = [line[i : i + 3800] for i in range(0, len(line), 3800)]
            chunks.extend(pieces)
            continue
        if current and size + len(line) + 1 > 3900:
            chunks.append("\n".join(current))
            current, size = [], 0
        current.append(line)
        size += len(line) + 1
    if current:
        chunks.append("\n".join(current))
    session = requests.Session()
    translated = []
    safe_title = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    block_cache = CACHE_DIR / "blocks"
    block_cache.mkdir(parents=True, exist_ok=True)
    for i, chunk in enumerate(chunks, 1):
        digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()[:12]
        block_path = block_cache / f"v1-{safe_title}-{i:04d}-{digest}.txt"
        if block_path.exists() and block_path.stat().st_size:
            block_translation = block_path.read_text(encoding="utf-8")
        else:
            block_translation = translate_chunk(chunk, session)
            if block_translation:
                temporary = block_path.with_suffix(".tmp")
                temporary.write_text(block_translation, encoding="utf-8")
                temporary.replace(block_path)
        translated.append(block_translation)
        if i % 25 == 0:
            print(f"{title}: translated {i}/{len(chunks)} source blocks", flush=True)
    return "\n\n".join(t for t in translated if t)


def to_plain_english(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[\u0900-\u097f]+", "", text)
    paragraphs = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = re.sub(r"\s+", " ", paragraph).strip()
        if paragraph:
            paragraphs.append(paragraph)
    text = "\n\n".join(paragraphs)
    terms = [
        (r"\bDharma[- ]?shastra\b", "sacred law code"),
        (r"\bDharma\b", "sacred law"),
        (r"\bAdharma\b", "wrongdoing"),
        (r"\bVarnas?\b", "class"),
        (r"\bAshramas?\b", "stage of life"),
        (r"\bYajnas?\b", "sacrifice"),
        (r"\bMantras?\b", "sacred formula"),
        (r"\bShraddhas?\b", "ancestral rite"),
        (r"\bPrayaschittas?\b", "penances"),
        (r"\bPrayascittas?\b", "penances"),
        (r"\bPindas?\b", "ancestral offerings"),
        (r"\bVedas?\b", "sacred revelations"),
    ]
    for pattern, replacement in terms:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"([.!?])\s*([.!?])", r"\1", text)
    return text


def source_chapter_starts(lines: list[str]) -> list[tuple[int, int]]:
    ordinal_to_number = {word: i // 2 + 1 for i, word in enumerate(ORDINALS)}
    aliases = {
        5: ("वश्चमो", "वश्चम"),
        6: ("षष्टो", "षष्ट"),
        7: ("सप्रमो", "सप्रम", "सत्रमो"),
        8: ("अष्टनो", "अष्टन", "अपए्रमो"),
        11: ("एकादक्लो", "एकादक्ल"),
        12: ("दरादशो", "दरादश"),
    }
    for number, words in aliases.items():
        for word in words:
            ordinal_to_number[word] = number
    markers = ("अध्याय", "ऽध्याय", "अभ्याय", "ऽभ्याय", "प्रश्न")
    ordered_words = sorted(ordinal_to_number, key=len, reverse=True)

    starts: list[tuple[int, int]] = []
    last_number = 0
    for line_index, line in enumerate(lines):
        compact = re.sub(r"\s+", "", line)
        if not any(marker in compact for marker in markers) or "इति" in compact:
            continue
        found = next((ordinal_to_number[word] for word in ordered_words if word in compact), None)
        if found is None or found <= last_number:
            continue
        starts.append((found, line_index))
        last_number = found
    return starts


def estimate_verse_count(lines: list[str]) -> int:
    if not lines:
        return 1
    devanagari_digits = str.maketrans("०१२३४५६७८९", "0123456789")
    marker = re.compile(r"[॥।|]+\s*([०-९0-9]{1,4})\s*(?:[॥।|]+)?\s*$")
    ordinal_words = sorted(
        set(ORDINALS) | {"वश्चमो", "वश्चम", "षष्टो", "षष्ट", "सप्रमो", "सप्रम",
                        "सत्रमो", "अष्टनो", "अष्टन", "एकादक्लो", "एकादक्ल",
                        "दरादशो", "दरादश", "अपए्रमो"},
        key=len,
        reverse=True,
    )
    limit = min(600, max(50, (len(lines) + 1) // 2 + 20))
    numbers: list[int] = []
    for line in lines:
        compact = re.sub(r"\s+", "", line)
        if "इति" in compact:
            continue
        if any(word in compact for word in ordinal_words) and any(
            marker_text in compact for marker_text in ("ध्याय", "ञ्याय", "भ्याय")
        ):
            continue
        match = marker.search(line.strip())
        if not match:
            continue
        try:
            number = int(match.group(1).translate(devanagari_digits))
        except ValueError:
            continue
        if 1 <= number <= limit:
            numbers.append(number)

    # Printed page references can look like verse numbers. Use the final
    # cluster of verse markers, which is usually the chapter's closing run.
    tail = numbers[-30:]
    clusters: list[list[int]] = []
    for number in sorted(tail):
        if clusters and number - clusters[-1][-1] <= 12:
            clusters[-1].append(number)
        else:
            clusters.append([number])
    candidates = [cluster for cluster in clusters if len(cluster) >= 2]
    if candidates:
        return max(candidates, key=lambda cluster: (len(cluster), cluster[-1]))[-1]
    if numbers:
        return numbers[-1]
    return max(1, (len(lines) + 1) // 2)


def make_chapter_contents(source_lines: list[str]) -> list[tuple[str, int]]:
    starts = source_chapter_starts(source_lines)
    if not starts:
        return [("Text", estimate_verse_count(source_lines))]
    chapters: list[tuple[str, int]] = []
    for index, (chapter_number, start) in enumerate(starts):
        end = starts[index + 1][1] if index + 1 < len(starts) else len(source_lines)
        verse_count = estimate_verse_count(source_lines[start:end])
        chapters.append((f"Chapter {chapter_number}", verse_count))
    return chapters


def mk_styles():
    return {
        "body": ParagraphStyle(
            "body", fontName="Cormorant", fontSize=9.6, leading=12.8,
            textColor=INK, alignment=TA_JUSTIFY, spaceAfter=7, allowWidows=0, allowOrphans=0,
        ),
        "section": ParagraphStyle(
            "section", fontName="Cormorant-Bold", fontSize=21, leading=23,
            textColor=INK, alignment=TA_LEFT, spaceAfter=10,
        ),
        "smallcaps": ParagraphStyle(
            "smallcaps", fontName="Cormorant-Bold", fontSize=8, leading=11,
            textColor=TERRA, alignment=TA_LEFT, spaceAfter=7,
        ),
        "toc": ParagraphStyle(
            "toc", fontName="Cormorant", fontSize=10.4, leading=14,
            textColor=INK, leftIndent=3, spaceAfter=4,
        ),
        "subtoc": ParagraphStyle(
            "subtoc", fontName="Cormorant", fontSize=10, leading=14,
            textColor=INK, leftIndent=20, firstLineIndent=-20, spaceAfter=6,
        ),
        "deck": ParagraphStyle(
            "deck", fontName="Cormorant", fontSize=12, leading=16,
            textColor=INK, alignment=TA_LEFT, spaceAfter=10,
        ),
    }


def cover_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(CREAM)
    canvas.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    # A calm, book-jacket scale crop of the user's supplied traditional painting.
    with Image.open(ART) as image:
        image = image.convert("RGB")
        image = image.crop((0, 0, image.width, min(650, image.height)))
        image.thumbnail((int(PAGE_W * 4), int(PAGE_H * 2)))
        image_path = OUTPUT_DIR / "cover-art-crop.jpg"
        image.save(image_path, quality=95)
        iw, ih = image.size
    target_h = PAGE_H * 0.62
    scale = max(PAGE_W / iw, target_h / ih)
    dw, dh = iw * scale, ih * scale
    canvas.drawImage(str(image_path), (PAGE_W - dw) / 2, PAGE_H - target_h,
                     width=dw, height=dh, preserveAspectRatio=True, mask="auto")
    canvas.setFillColor(CREAM)
    canvas.rect(0, 0, PAGE_W, PAGE_H - target_h, stroke=0, fill=1)
    canvas.setFillColor(TERRA)
    canvas.setFont("Cormorant-Bold", 8)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H * 0.405, "CLASSIC EDITION")
    canvas.setFillColor(TEAL)
    canvas.rect(0, 0, PAGE_W, PAGE_H * 0.39, stroke=0, fill=1)
    canvas.setFillColor(CREAM)
    canvas.setFont("Cormorant", 8)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H * 0.32, "A CLASSIC OF INDIAN LAW AND ETHICS")
    canvas.setFont("Cormorant-Bold", 25)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H * 0.25, "THE LAW BOOKS OF THE SAGES")
    canvas.setFillColor(TERRA)
    canvas.setFont("Cormorant-Bold", 11)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H * 0.18, "SMRITI SANDARBHA")
    canvas.setFillColor(CREAM)
    canvas.setFont("Cormorant", 12)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H * 0.12, "English translation")
    canvas.restoreState()


def on_page(canvas, doc):
    canvas.saveState()
    if doc.page == 1:
        cover_page(canvas, doc)
    else:
        canvas.setFillColor(PAPER)
        canvas.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        canvas.setFillColor(MUTED)
        canvas.setFont("Cormorant", 7.5)
        canvas.drawCentredString(PAGE_W / 2, PAGE_H - 23, "THE LAW BOOKS OF THE SAGES")
        canvas.setStrokeColor(colors.HexColor("#D8D1C4"))
        canvas.setLineWidth(0.45)
        canvas.line(41, PAGE_H - 31, PAGE_W - 41, PAGE_H - 31)
        canvas.drawCentredString(PAGE_W / 2, 18, str(doc.page))
    canvas.restoreState()


def add_main_contents(story, styles):
    story.append(PageBreak())
    story.append(Paragraph("CONTENTS", styles["smallcaps"]))
    story.append(Paragraph("The Smritis", styles["section"]))
    rows = []
    for start in range(0, len(SMRITIS), 2):
        left = SMRITIS[start]
        right = SMRITIS[start + 1] if start + 1 < len(SMRITIS) else None
        left_cell = Paragraph(f"<font name='Cormorant-Bold' color='#C95836'>{start+1:02d}</font>  {escape(left.title)}", styles["toc"])
        right_cell = Paragraph(f"<font name='Cormorant-Bold' color='#C95836'>{start+2:02d}</font>  {escape(right.title)}", styles["toc"]) if right else ""
        rows.append([left_cell, right_cell])
    tbl = Table(rows, colWidths=[(PAGE_W - 96) / 2] * 2, hAlign="LEFT")
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 13),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(tbl)


def add_subcontents(story, item: Smriti, chapters: list[tuple[str, int]], styles):
    story.append(PageBreak())
    story.append(Paragraph(escape(item.title.upper()), styles["smallcaps"]))
    story.append(Paragraph("Contents", styles["section"]))
    story.append(Paragraph("Chapters", ParagraphStyle(
        "chapter_contents", fontName="Cormorant-Bold", fontSize=10, leading=13,
        textColor=INK, spaceAfter=8,
    )))
    for chapter_title, verse_count in chapters:
        verse_entries = [
            Paragraph(
                f"<font name='Cormorant-Bold' color='#C95836'>{number}</font>)  Verse {number}",
                styles["subtoc"],
            )
            for number in range(1, verse_count + 1)
        ]
        half = (len(verse_entries) + 1) // 2
        data = [[Paragraph(
            f"{escape(chapter_title)}  ·  Verses 1–{verse_count}", styles["smallcaps"]
        ), ""]]
        data.extend([
            [verse_entries[i] if i < len(verse_entries) else "",
             verse_entries[i + half] if i + half < len(verse_entries) else ""]
            for i in range(half)
        ])
        table = Table(data, colWidths=[(PAGE_W - 92) / 2] * 2, repeatRows=1)
        table.setStyle(TableStyle([
            ("SPAN", (0, 0), (1, 0)),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(table)
    story.append(PageBreak())


def add_text(story, translated: str, item: Smriti, styles):
    story.append(Paragraph(escape(item.title.upper()), styles["smallcaps"]))
    story.append(Paragraph(escape(item.title), styles["section"]))
    story.append(Spacer(1, 7))
    # Preserve paragraph/verse line breaks from the source or segment record.
    for raw in re.split(r"\n\s*\n", translated):
        raw = re.sub(r"\s+", " ", raw).strip()
        if not raw:
            continue
        story.append(Paragraph(escape(raw), styles["body"]))


def build() -> None:
    if len(SMRITIS) != 56:
        raise RuntimeError(f"Expected 56 Smritis, found {len(SMRITIS)}")
    decode_assets()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    volume_lines: dict[int, list[str]] = {}
    for volume, name in enumerate(IA_FILES, 1):
        dest = SOURCE_DIR / name
        archive_download(name, dest)
        volume_lines[volume] = dest.read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"Source volume {volume}: {len(volume_lines[volume])} OCR lines", flush=True)

    styles = mk_styles()
    story = []
    # The cover is drawn by the first-page callback; the cream/red/teal palette
    # and traditional painting follow the user's supplied paperback reference.
    story.append(PageBreak())
    story.append(Paragraph("THE LAW BOOKS OF THE SAGES", ParagraphStyle(
        "title", fontName="Cormorant-Bold", fontSize=25, leading=30,
        textColor=INK, alignment=TA_LEFT, spaceAfter=18,
    )))
    story.append(Paragraph("SMRITI SANDARBHA", styles["smallcaps"]))
    story.append(Paragraph("English translation", styles["deck"]))
    add_main_contents(story, styles)

    completed = 0
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for index, item in enumerate(SMRITIS, 1):
        lines = deva_lines(item, volume_lines[item.volume])
        if not lines:
            raise RuntimeError(f"No Sanskrit OCR text found for {item.title}")
        cache_path = CACHE_DIR / f"v1-{index:02d}.txt"
        if cache_path.exists() and cache_path.stat().st_size >= 80:
            translated = cache_path.read_text(encoding="utf-8")
            source_type = "cached translation"
        else:
            translated = api_text(item)
            source_type = "Pramana" if translated else "Archive OCR"
            if not translated:
                translated = translate_sanskrit(lines, item.title)
            translated = to_plain_english(translated)
            cache_path.write_text(translated, encoding="utf-8")
        if len(translated) < 80:
            raise RuntimeError(f"Translation too short for {item.title}: {len(translated)} chars")
        chapters = make_chapter_contents(lines)
        print(f"Contents {item.title}: {chapters}", flush=True)
        add_subcontents(story, item, chapters, styles)
        add_text(story, translated, item, styles)
        completed += 1
        print(f"Prepared {index:02d}/56 {item.title}: {len(lines)} source lines, {len(translated)} English characters ({source_type})", flush=True)

    frame = Frame(42, 38, PAGE_W - 84, PAGE_H - 78, id="body", leftPadding=0, rightPadding=0, topPadding=8, bottomPadding=4)
    template = PageTemplate(id="pages", frames=[frame], onPage=on_page)
    doc = BaseDocTemplate(str(OUTPUT), pagesize=(PAGE_W, PAGE_H), title="The Law Books of the Sages — Smriti Sandarbha", author="", pageCompression=1)
    doc.addPageTemplates([template])
    doc.build(story)
    if completed != 56 or not OUTPUT.exists() or OUTPUT.stat().st_size < 1_000_000:
        raise RuntimeError("The complete 56-text book was not generated")
    print(f"BUILT {OUTPUT} ({OUTPUT.stat().st_size} bytes)", flush=True)


if __name__ == "__main__":
    build()

#!/usr/bin/env python3
"""Extract only named Sridhara Sanskrit commentary blocks from pinned Vishvasa witnesses."""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "Scriptures/Data/Sridhara"
PURANA_REV = "dc971cbbfd9be928560eea09ba2a859ddec1f711"
GITA_REV = "8cd4d2bb95c93b9fa056f667a9faa11869cacbc5"
GITA_COUNTS = (47,72,43,42,29,47,30,28,34,42,55,20,34,27,20,24,28,78)
BH_COUNTS = (19,10,33,31,26,19,15,24,24,90,31,13)
VP_COUNTS = (22,16,18,24,38,8)
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
TOKEN = re.compile(r"<details\b[^>]*>(?:\s*<summary\b[^>]*>(.*?)</summary\s*>)?|</details\s*>", re.S | re.I)
NUMBER = re.compile(r"॥\s*([0-9०-९]+(?:\s*[-–—.,।,]\s*[0-9०-९]+)*)\s*॥")
AUTHOR = re.compile(r"^(?:श्रीधर(?:[-\s]स्वामी|ः)?|श्रीधरी)(?:\s*\((?:भावार्थ[-\s]?दीपिका|सुबोधिनी|स्वात्मप्रकाश|आत्मप्रकाश)\))?(?:\s*[-–—]\s*अवतारिका)?$")
MULA = re.compile(r"^मूलम्(?:\s*[-–—]\s*प्रसिद्धम्|\s*\(गोरक्षपुरम्\))?$")

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

def labels(text):
    return [re.sub(r"\s+", "", s.translate(DIGITS)) for s in NUMBER.findall(text)]

def clean(text):
    # Exclude modern Markdown footnote apparatus. No Sanskrit spelling repairs.
    text = re.sub(r"(?m)^[ \t]*\[\^[^\]\n]+\]:[^\n]*(?:\n(?:[ \t]{2,}[^\n]*|[ \t]*\n))*", "", text)
    text = re.sub(r"\[\^[^\]\n]+\]", "", text)
    text = re.sub(r"\[([^\]\n]+)\]\([^)\n]+\)", r"\1", text)
    text = re.sub(r"(?m)^\s*>\s?", "", text)
    return text.replace("**", "").replace("__", "").strip()

def extract(path, source_root, fixed_verse=None):
    raw = path.read_text(encoding="utf-8")
    stack, units, issues, unknown = [], [], [], set()
    current = []
    for token in TOKEN.finditer(raw):
        if not token.group(0).startswith("</"):
            label = re.sub(r"<[^>]+>", "", token.group(1) or "").strip()
            label = re.sub(r"\s+", " ", label)
            if label.startswith("विश्वास-प्रस्तुतिः"):
                current = []
            if ("श्रीधर" in label or "श्रीधरी" in label) and not AUTHOR.fullmatch(label):
                unknown.add(label)
            stack.append((label, token.end(), token.start(), list(current)))
            continue
        if not stack:
            continue
        label, start, opening, before = stack.pop()
        body = raw[start:token.start()]
        if MULA.fullmatch(label):
            current = labels(clean(body))
        if not AUTHOR.fullmatch(label):
            continue
        locator = {"path": path.relative_to(source_root).as_posix(),
                   "line_start": raw.count("\n", 0, opening) + 1,
                   "line_end": raw.count("\n", 0, token.end()) + 1}
        if re.search(r"<details\b|<summary\b", body, re.I):
            issues.append({"locator": locator, "reason": "nested commentary markup requires manual extraction"})
            continue
        sanskrit = clean(body)
        if not re.search(r"[\u0904-\u0939]", sanskrit):
            issues.append({"locator": locator, "reason": "no Sanskrit in named block"})
            continue
        unit = {"label": label, "locator": locator,
                "sanskrit": sanskrit, "source_verse_labels": before,
                "commentary_number_labels": labels(sanskrit),
                "kind": "introduction" if "अवतारिका" in label else "commentary"}
        if fixed_verse is not None:
            unit["verse_file_number"] = fixed_verse
        units.append(unit)
    for label, start, opening, _ in stack:
        if AUTHOR.fullmatch(label):
            issues.append({"locator": {"path": path.relative_to(source_root).as_posix(),
                                       "line_start": raw.count("\n", 0, opening) + 1},
                           "reason": "unclosed named block"})
    return units, issues, sorted(unknown)

def chapter_files(folder):
    for path in sorted(folder.glob("*.md")):
        m = re.fullmatch(r"(\d+)(?:_[^/]+)?\.md", path.name)
        if m:
            yield int(m.group(1)), path

def write_work(name, title, repo, revision, grouped, expected, gita=False):
    summary = {"title": title, "author": "Śrīdhara Svāmī", "source_repository": repo,
               "source_commit": revision, "status": "mechanically extracted, not edition-collated",
               "expected_chapters": sum(len(chapters) for chapters in expected.values()),
               "chapters": [], "missing_chapters": [], "unknown_author_labels": []}
    unknown = set()
    for (part, chapter), inputs in sorted(grouped.items()):
        if part not in expected or chapter not in expected[part]:
            continue
        units, issues, sources = [], [], []
        for root, path, verse in inputs:
            u, e, labels_ = extract(path, root, verse)
            units.extend(u)
            issues.extend(e)
            unknown.update(labels_)
            sources.append({"path": path.relative_to(root).as_posix(), "sha256": sha(path)})
        for i, unit in enumerate(units, 1):
            unit["id"] = f"{part}.{chapter}.{i}" if not gita else f"{chapter}.{unit['verse_file_number']}.{i}"
        rel = f"chapter-{chapter:02d}.json" if gita else f"{part:02d}/chapter-{chapter:02d}.json"
        dump(DATA / name / rel, {"part": part, "chapter": chapter, "sources": sources,
                                  "units": units, "issues": issues})
        info = {"part": part, "chapter": chapter, "file": rel,
                "blocks": len(units), "issues": len(issues),
                "status": "source_present" if units else "no_named_commentary_found"}
        if gita:
            present = {u["verse_file_number"] for u in units}
            info["verse_files_with_commentary"] = sorted(present)
            info["verse_files_without_named_commentary"] = sorted(set(range(1, GITA_COUNTS[chapter-1]+1)) - present)
        summary["chapters"].append(info)
    for part, chapters in expected.items():
        for chapter in chapters:
            if (part, chapter) not in grouped:
                summary["missing_chapters"].append([part, chapter])
    summary["unknown_author_labels"] = sorted(unknown)
    summary["chapters_with_commentary"] = sum(x["blocks"] > 0 for x in summary["chapters"])
    summary["commentary_blocks"] = sum(x["blocks"] for x in summary["chapters"])
    dump(DATA / name / "index.json", summary)
    return summary

def purana(root, prefix, counts):
    grouped = defaultdict(list)
    for folder in sorted((root / prefix).iterdir()):
        if not folder.is_dir() or not re.fullmatch(r"(?:0[1-9]|1[0-2])(?:a|b)?", folder.name):
            continue
        part = int(folder.name[:2])
        if part > len(counts):
            continue
        for chapter, file in chapter_files(folder):
            if 1 <= chapter <= counts[part-1]:
                grouped[(part, chapter)].append((root, file, None))
    return grouped

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("purana", type=Path)
    parser.add_argument("gita", type=Path)
    args = parser.parse_args()
    purana_repo = "https://github.com/vishvAsa/purANam_vaiShNavam"
    gita_repo = "https://github.com/vishvAsa/mahAbhAratam"
    bg = defaultdict(list)
    gita_root = args.gita / "vyAsaH/shlokashaH/bhagavad-gItA-parva/sarva-prastutiH"
    for folder in sorted(gita_root.iterdir()):
        m = re.match(r"(\d{2})_", folder.name)
        if not folder.is_dir() or not m:
            continue
        chapter = int(m.group(1))
        if not 1 <= chapter <= 18:
            continue
        for verse, file in chapter_files(folder):
            bg[(1, chapter)].append((args.gita, file, verse))
    bh = purana(args.purana, "bhAgavatam/sarva-prastutiH", BH_COUNTS)
    vp = purana(args.purana, "viShNu-purANam/sarva-prastutiH", VP_COUNTS)
    summaries = {
        "Bhagavata": write_work("Bhagavata", "Bhāvārthadīpikā", purana_repo, PURANA_REV, bh,
                               {i: range(1,n+1) for i,n in enumerate(BH_COUNTS,1)}),
        "Vishnu": write_work("Vishnu", "Ātmaprakāśa", purana_repo, PURANA_REV, vp,
                             {i: range(1,n+1) for i,n in enumerate(VP_COUNTS,1)}),
        "Gita": write_work("Gita", "Subodhinī", gita_repo, GITA_REV, bg, {1: range(1,19)}, True)
    }
    # Refuse a catastrophic empty or wrong-path extraction, but record honest source gaps.
    for name, info in summaries.items():
        if info["chapters_with_commentary"] == 0 or info["commentary_blocks"] == 0:
            raise RuntimeError(f"No commentary extracted for {name}; check upstream format")
        if len(info["chapters"]) != info["expected_chapters"]:
            raise RuntimeError(f"Missing chapter source files for {name}: {info['missing_chapters']}")
    existing = ROOT / "Scriptures/Data/bhagavad-gita-sridhara-source"
    old_gita = []
    for n in range(1,19):
        path = existing / f"chapter-{n}.json"
        if path.exists():
            verses = json.loads(path.read_text(encoding="utf-8")).get("verses", {})
            old_gita.append({"chapter": n, "file": f"../bhagavad-gita-sridhara-source/{path.name}",
                             "entries": len(verses),
                             "nonempty_sanskrit": sum(isinstance(v,str) and bool(v.strip()) for v in verses.values())})
    manifest = {
        "author": "Śrīdhara Svāmī", "script": "Devanagari", "status": "source transcription; not independently proofread",
        "method": "Only explicitly named Sridhara details blocks, in upstream order. Markdown emphasis and footnote apparatus removed; no conjectural Sanskrit or translations. Source verse labels are contextual anchors, not verified commentary coverage. Commentary number labels are retained separately; ranges, introductions and possible variants remain unsplit.",
        "reuse": "Medieval Sanskrit commentary is public-domain text; modern editorial apparatus is excluded where mechanically identifiable. Upstream transcription/edition rights not independently established.",
        "works": {name: {"index": name+"/index.json", "expected_chapters": info["expected_chapters"],
                         "chapters_with_commentary": info["chapters_with_commentary"],
                         "commentary_blocks": info["commentary_blocks"]}
                  for name, info in summaries.items()},
        "existing_gita_source": old_gita,
        "comparison_sources": {
            "Bhagavata": "https://grantha.jiva.org/index.php?e_no=522&show=entry",
            "Bhagavata_print": "https://archive.org/details/Bhagavata_with_Sridhari_Tika_Ramtej_Pandey_1949_PanditPustakalay",
            "Vishnu_parts_1_3": "https://grantha.jiva.org/index.php?e_no=715&show=entry",
            "Vishnu_parts_4_6": "https://grantha.jiva.org/index.php?e_no=821&show=entry",
            "Gita": "https://github.com/vedicscriptures/bhagavad-gita"
        }
    }
    dump(DATA / "index.json", manifest)
    print(json.dumps(manifest["works"], indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()

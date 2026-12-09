#!/usr/bin/env python3
"""Assemble the original public URL tree from the organized source folders."""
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
        print(f"Assembled {len(seen)} public files.")
        site.rename(ROOT / "site")
        tools.rename(ROOT / "tools")

if __name__ == "__main__":
    main()

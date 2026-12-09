#!/usr/bin/env python3
"""Build public URLs from the five canonical source folders, without editing content."""
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ("Scriptures", "Articles", "Other", "Website", "Code")
LEGACY = ("articles", "assets", "books", "indology", "introduction-to-hinduism",
          "pages", "purana-library", "search", "site", "tools", "index.html",
          "404.html", "favicon.svg", "sitemap.xml", "ADVAITA_READER_AUDIT_METHODOLOGY.md",
          "SITE_MAINTENANCE.md", "WORD_GLOSS_PROGRESS.md")

def copy_files(source, destination, allow_replace=False):
    if not source.is_dir():
        raise RuntimeError(f"Missing source directory: {source}")
    for item in sorted(source.rglob("*")):
        if item.is_symlink():
            raise RuntimeError(f"Unexpected source symlink: {item}")
        if not item.is_file():
            continue
        target = destination / item.relative_to(source)
        if target.exists() and not allow_replace:
            raise RuntimeError(f"Duplicate destination: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)

def main():
    # Fresh checkout only; never delete or overwrite local source files.
    occupied = [name for name in LEGACY if (ROOT / name).exists() or (ROOT / name).is_symlink()]
    if occupied:
        raise RuntimeError("Build requires a fresh checkout; existing output paths: " + ", ".join(occupied))
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        stage = Path(temp)
        site = stage / "site"
        site.mkdir()
        for category in CATEGORIES:
            copy_files(ROOT / category / "public", site)
        # Keep the existing validation contracts. Only site/ is published;
        # these root copies are ephemeral, not tracked source.
        for item in site.iterdir():
            if item.name == ".gitignore":
                continue
            target = stage / item.name
            if item.is_dir():
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)
        copy_files(ROOT / "Code/root-variants", stage, allow_replace=True)
        copy_files(ROOT / "Code/tools", stage / "tools")
        copy_files(ROOT / "Code/docs", stage)
        unexpected = {p.name for p in stage.iterdir()} - set(LEGACY)
        if unexpected:
            raise RuntimeError(f"Unexpected output paths: {unexpected}")
        count = sum(p.is_file() for p in site.rglob("*"))
        for item in stage.iterdir():
            item.rename(ROOT / item.name)
    print(f"Assembled {count} public files at their original relative URLs.")

if __name__ == "__main__":
    main()

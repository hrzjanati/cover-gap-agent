"""RULES.md, rule 2: every source file belongs to a documented feature."""

import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "src" / "covergap"
SHARED = {"__init__.py", "conftest.py"}


def test_every_source_file_is_documented():
    pages = [p for p in (ROOT / "docs" / "features").glob("*.md") if p.name != "_template.md"]
    text = "\n".join(p.read_text() for p in pages)
    files = [p for p in SOURCE.rglob("*") if p.suffix in {".py", ".js", ".css", ".html"}]
    names = {str(p.relative_to(SOURCE)) for p in files if p.name not in SHARED}
    assert not sorted(n for n in names if f"`{n}`" not in text)


def test_links_between_pages_work():
    pages = [ROOT / "README.md", ROOT / "RULES.md", *(ROOT / "docs").rglob("*.md")]
    for page in pages:
        for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", page.read_text()):
            assert (page.parent / link).exists(), f"{page.name}: {link}"


def test_every_feature_page_is_listed():
    index = (ROOT / "docs" / "README.md").read_text()
    for page in (ROOT / "docs" / "features").glob("[!_]*.md"):
        assert page.name in index

"""Reads the help articles in data/kb/.

Every article starts with a small header, and the text a customer would read follows it:

    ---
    id: KB-01
    title: Export your data to CSV
    category: Data
    ---
"""

from dataclasses import dataclass
from pathlib import Path

from supportorbit.config import ROOT

FOLDER = ROOT / "data" / "kb"


@dataclass(frozen=True)
class Article:
    id: str
    title: str
    category: str
    text: str


def read_article(path: Path) -> Article:
    try:
        before, header, text = path.read_text(encoding="utf-8").split("---\n", 2)
        fields = [tuple(line.split(": ", 1)) for line in header.splitlines()]
        names, values = zip(*fields, strict=True)
    except ValueError:
        raise ValueError(f"{path.name}: the header is missing or broken") from None
    values = [value.strip() for value in values]
    if before or names != ("id", "title", "category") or not all([*values, text.strip()]):
        raise ValueError(f"{path.name}: an article needs an id, a title and a category, in this order, and a text")
    if not path.name.startswith(f"{values[0].lower()}-"):
        raise ValueError(f"{path.name}: the file name must start with the id, {values[0]}")
    return Article(*values, text=text.strip())


def load_articles(folder: Path = FOLDER) -> list[Article]:
    """All articles in order. SOURCES.md is the only other file that may be there."""
    articles = [read_article(path) for path in sorted(folder.glob("*.md")) if path.name != "SOURCES.md"]
    ids = [article.id for article in articles]
    twice = sorted({id for id in ids if ids.count(id) > 1})
    if twice:
        raise ValueError(f"{twice} is used by more than one article")
    return articles

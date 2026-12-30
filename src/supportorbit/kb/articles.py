"""Reads the help articles in data/kb/.

Every article starts with a small header, and the text a customer would read follows it:

    ---
    id: KB-01
    title: Export your data to CSV
    category: Data
    ---
"""

import re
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
    def refuse(reason: str) -> ValueError:
        return ValueError(f"{path.name}: {reason}")

    try:
        before, header, text = path.read_text(encoding="utf-8-sig").split("---\n", 2)
        names, values = zip(*(line.split(": ", 1) for line in header.splitlines()), strict=True)
    except UnicodeDecodeError:
        raise refuse("save this file as UTF-8") from None
    except ValueError:
        raise refuse("the header is missing or broken") from None
    values = [re.sub(r'^"(.*)"$', r"\1", value.strip()) for value in values]  # YAML users like quotes around a title
    if before or names != ("id", "title", "category") or not all([*values, text.strip()]):
        raise refuse("an article needs an id, a title and a category, in this order, and a text")
    if re.search(r"^id: KB-", text, re.M):
        raise refuse("this file holds a second article")
    if not re.fullmatch(r"KB-\d\d", values[0]) or not path.name.startswith(f"{values[0].lower()}-"):
        raise refuse(f"the id must look like KB-01 and stand at the start of the file name, not {values[0]}")
    return Article(*values, text=text.strip())


def load_articles(folder: Path = FOLDER) -> list[Article]:
    """All articles in order. A file that is not an article is an error, so that none gets lost."""
    files = [path for path in sorted(folder.iterdir()) if path.name != "SOURCES.md" and path.name[0] != "."]
    strange = [path.name for path in files if path.suffix != ".md"]
    if strange or not files:
        raise ValueError(f"{folder} must hold articles that end in .md, but found {strange or 'nothing'}")
    articles = [read_article(path) for path in files]
    ids = [article.id for article in articles]
    twice = sorted({id for id in ids if ids.count(id) > 1})
    if twice:
        raise ValueError(f"{twice} is used by more than one article")
    return articles

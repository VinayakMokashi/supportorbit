"""Cuts articles into chunks, the pieces that are searched and handed to the model.

A cut is only made at a heading, so no chunk begins in the middle of a list of steps.
"""

import re
from dataclasses import dataclass

from supportorbit.kb.articles import Article

MAX_WORDS = 300


@dataclass(frozen=True)
class Chunk:
    id: str  # KB-18.2 is the second piece of KB-18
    article: str
    title: str
    category: str
    section: str  # the heading it begins with, or "" at the top of an article
    text: str


def split(article: Article, max_words: int = MAX_WORDS) -> list[Chunk]:
    """Put as many whole sections into each chunk as fit."""
    groups: list[list[str]] = []
    room = 0
    for section in re.split(r"\n+(?=## )", article.text):
        words = len(section.split())
        if words > max_words:
            start = section.splitlines()[0]
            raise ValueError(f"{article.id}: the part that begins with {start!r} has {words} words. Add a heading to it.")
        if words > room:
            groups.append([])
            room = max_words
        groups[-1].append(section)
        room -= words
    return [
        Chunk(
            id=f"{article.id}.{number}",
            article=article.id,
            title=article.title,
            category=article.category,
            section=group[0].splitlines()[0][3:] if group[0].startswith("## ") else "",
            text="\n\n".join(group),
        )
        for number, group in enumerate(groups, 1)
    ]

"""From a question to an answer that names its sources."""

import re
from dataclasses import dataclass
from datetime import date

from supportorbit.kb.index import Hit, Index
from supportorbit.llm import LLM, text_of
from supportorbit.prompts import system_prompt

CHUNKS = 5  # with three, one of two questions in the same message often goes without its article

INTRO = (
    "Our search found these help articles for the message at the end. Some of them may have nothing to do with it. "
    "The customer cannot see them."
)


@dataclass(frozen=True)
class Answer:
    text: str
    sources: dict[str, str]  # the help articles it names: id -> title
    hits: list[Hit]  # what the search found


def answer_from_kb(question: str, index: Index, llm: LLM, today: date) -> Answer:
    """Search the help articles and let the model answer from what the search found."""
    hits = index.search(question, CHUNKS)
    message = llm.create(
        purpose="answer",
        system=system_prompt(today),
        messages=[{"role": "user", "content": with_articles(question, hits, index)}],
    )
    text = text_of(message)
    if message.stop_reason != "end_turn" or not text:
        raise RuntimeError(f"The model did not finish its answer (stop reason: {message.stop_reason}).")
    titles = {hit.chunk.article: hit.chunk.title for hit in hits}
    named = dict.fromkeys(re.findall(r"\bKB-\d\d\b", text))
    return Answer(text, {id: titles[id] for id in named if id in titles}, hits)


def with_articles(question: str, hits: list[Hit], index: Index) -> str:
    """What the model gets to read: first the articles, then the customer's message.

    The search finds a piece of an article, but the steps may stand in another piece. So the model
    gets the whole article.
    """
    parts = [INTRO]
    for id, title in dict.fromkeys((hit.chunk.article, hit.chunk.title) for hit in hits):
        text = "\n\n".join(chunk.text for chunk in index.chunks if chunk.article == id)
        parts.append(f'<article id="{id}" title="{title}">\n{text}\n</article>')
    # Without a real "<", a customer cannot write something that looks like one of our articles.
    message = question.replace("<", "&lt;")
    return "\n\n".join([*parts, f"<message>\n{message}\n</message>"])

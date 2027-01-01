"""What the model gets to read for a question, and what we read from its answer."""

import re
from collections.abc import Iterable

from supportorbit.kb.index import Hit, Index
from supportorbit.llm import Message, Unfinished, text_of
from supportorbit.prompts import said_by

CHUNKS = 5  # with three, one of two questions in the same message often goes without its article
LONGEST = 4000  # characters. We search for each sentence on its own, so a very long text would take many seconds

INTRO = (
    "Our search found these help articles for the message at the end. Some of them may have nothing to do with it. "
    "The customer cannot see them."
)


class UnusableMessage(Exception):
    """There is nothing to answer. The text of the error is written for the customer."""


def cleaned(question: str) -> str:
    """The message without spaces around it, and without halves of emojis, which crash the search model."""
    question = question.encode(errors="ignore").decode().strip()
    if not question:
        raise UnusableMessage("Please type your question.")
    if len(question) > LONGEST:
        raise UnusableMessage(f"This message is too long for me. Please keep it to {LONGEST:,} characters at most.")
    return question


def with_articles(question: str, hits: list[Hit], index: Index) -> str:
    """What the model gets to read: first the articles, then the customer's message.

    The search finds a piece of an article, but the steps may stand in another piece. So the model
    gets the whole article.
    """
    parts = [INTRO]
    for id, title in dict.fromkeys((hit.chunk.article, hit.chunk.title) for hit in hits):
        parts.append(f'<article id="{id}" title="{title}">\n{article_text(id, index)}\n</article>')
    message = said_by("customer", question.replace("<", "&lt;"))
    return "\n\n".join([*parts, f"<message>\n{message}\n</message>"])


def article_text(id: str, index: Index) -> str:
    return "\n\n".join(chunk.text for chunk in index.chunks if chunk.article == id)


def finished_text(message: Message, before: Iterable[str] = ()) -> str:
    """What the customer reads. `before` is what the model wrote earlier in its turn, beside the tool calls."""
    text = "\n\n".join(filter(None, [*before, text_of(message)]))
    if message.stop_reason != "end_turn" or not text:
        raise Unfinished(f"The model did not finish its answer (stop reason: {message.stop_reason}).")
    return text


def titles(hits: list[Hit]) -> dict[str, str]:
    return {hit.chunk.article: hit.chunk.title for hit in hits}


def named_in(text: str, articles: dict[str, str]) -> dict[str, str]:
    """Those of the `articles` (id -> title) that the text names, in the same order as the text."""
    return {id: articles[id] for id in dict.fromkeys(re.findall(r"\bKB-\d\d\b", text)) if id in articles}

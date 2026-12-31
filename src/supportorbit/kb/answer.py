"""From a question to an answer that names its sources."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from supportorbit.kb.index import Hit, Index
from supportorbit.llm import LLM, Message, text_of
from supportorbit.prompts import system_prompt

CHUNKS = 5  # with three, one of two questions in the same message often goes without its article
LONGEST = 4000  # characters. We search for each sentence on its own, so a very long text would take many seconds

INTRO = (
    "Our search found these help articles for the message at the end. Some of them may have nothing to do with it. "
    "The customer cannot see them."
)
# Only for `answer_from_kb`, which has no tools. Article KB-12 promises that the assistant can look up orders.
NO_LOOKUP = (
    "You cannot look up orders in this conversation, even if an article says that you can. Do not offer it, and do "
    "not ask for an order number. If the answer depends on an order, say that you cannot see it yourself, pass the "
    "question on to the team, and say within what time a person replies."
)


class UnusableMessage(Exception):
    """There is nothing to answer. The text of the error is written for the customer."""


@dataclass(frozen=True)
class Answer:
    text: str
    sources: dict[str, str]  # the help articles it names: id -> title
    hits: list[Hit]  # what the search found


def answer_from_kb(question: str, index: Index, llm: LLM, today: date) -> Answer:
    """Search the help articles and let the model answer from what the search found."""
    question = cleaned(question)
    hits = index.search(question, CHUNKS)
    message = llm.create(
        purpose="answer",
        system=system_prompt(today),
        messages=[{"role": "user", "content": f"{NO_LOOKUP}\n\n{with_articles(question, hits, index)}"}],
    )
    text = finished_text(message)
    return Answer(text, named_in(text, titles(hits)), hits)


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
        text = "\n\n".join(chunk.text for chunk in index.chunks if chunk.article == id)
        parts.append(f'<article id="{id}" title="{title}">\n{text}\n</article>')
    # Without a real "<", a customer cannot write something that looks like one of our articles.
    message = question.replace("<", "&lt;")
    return "\n\n".join([*parts, f"<message>\n{message}\n</message>"])


def finished_text(message: Message, before: Iterable[str] = ()) -> str:
    """What the customer reads. `before` is what the model wrote earlier in its turn, beside the tool calls."""
    text = "\n\n".join(filter(None, [*before, text_of(message)]))
    if message.stop_reason != "end_turn" or not text:
        raise RuntimeError(f"The model did not finish its answer (stop reason: {message.stop_reason}).")
    return text


def titles(hits: list[Hit]) -> dict[str, str]:
    return {hit.chunk.article: hit.chunk.title for hit in hits}


def named_in(text: str, articles: dict[str, str]) -> dict[str, str]:
    """Those of the `articles` (id -> title) that the text names, in the same order as the text."""
    return {id: articles[id] for id in dict.fromkeys(re.findall(r"\bKB-\d\d\b", text)) if id in articles}

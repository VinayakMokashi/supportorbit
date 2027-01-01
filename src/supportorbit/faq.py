"""The short way for a general question, such as "How do I export my data to CSV?".

The model gets our instructions, the help articles and the question. It does not get to know who is asking or what was said
before, and it has no tools. So nothing about a customer can be in the answer, and everybody who asks the same can get it.
"""

import re
from datetime import date

from supportorbit.cache import fingerprint, same
from supportorbit.config import AGENT_EFFORT, AGENT_MODEL
from supportorbit.guardrails.input_check import Signs
from supportorbit.kb.answer import CHUNKS, finished_text, with_articles
from supportorbit.kb.index import Hit, Index
from supportorbit.llm import LLM
from supportorbit.memory import Message
from supportorbit.prompts import system_prompt

FOR_EVERYBODY = (
    "From our app, not from the customer: this is a general question, and everybody who asks it gets this answer of yours. So "
    "you do not know who is writing. Use no name, even if there is one in the message. Answer from the help articles alone, "
    "and say nothing about an account, an order, a ticket or an earlier conversation."
)
NUMBER = re.compile(r"\d\d ?\d{3}|\bT-\d", re.I)  # of an order or a ticket


def is_general(question: str, before: list[Message], signs: Signs) -> bool:
    """Only the model can tell, in the input check. But our code knows things that speak against it, and then the model has no say.

    If the customer has written anything else in this conversation, it can matter for the answer. Whoever says "There are twelve of
    us" and then asks "Which plan is the right one?" does not want to hear the same as everybody.
    """
    said_more = any(line.sender == "customer" and same(line.text) != same(question) for line in before)
    return signs.general and not (signs.found or signs.ticket or said_more or NUMBER.search(question))


def general_answer(question: str, hits: list[Hit], index: Index, today: date, llm: LLM) -> str:
    content = f"{FOR_EVERYBODY}\n\n{with_articles(question, hits, index)}"
    message = llm.create(purpose="general answer", system=system_prompt(today), messages=[{"role": "user", "content": content}])
    return finished_text(message)


def made_with(index: Index, today: date) -> str:
    """Everything beside the question that decides what an answer looks like. If any of it changes, the cache begins anew."""
    return fingerprint(index.version, system_prompt(today), FOR_EVERYBODY, AGENT_MODEL, AGENT_EFFORT, CHUNKS)

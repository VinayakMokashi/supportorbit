"""The short way for a general question, such as "How do I export my data to CSV?".

The model gets our instructions, the help articles and the question. It does not get to know who is asking or what was said
before, and it has no tools. So nothing about a customer can be in the answer, and everybody who asks the same can get it.
"""

from datetime import date

from supportorbit.cache import fingerprint
from supportorbit.config import AGENT_EFFORT, AGENT_MODEL
from supportorbit.kb.answer import CHUNKS, finished_text, with_articles
from supportorbit.kb.index import Hit, Index
from supportorbit.llm import LLM
from supportorbit.prompts import system_prompt

FOR_EVERYBODY = (
    "From our app, not from the customer: this is a general question, and everybody who asks it gets this answer of yours. So "
    "you do not know who is writing. Answer from the help articles alone, and say nothing about an account, an order, a "
    "ticket or an earlier conversation."
)


def general_answer(question: str, hits: list[Hit], index: Index, today: date, llm: LLM) -> str:
    content = f"{FOR_EVERYBODY}\n\n{with_articles(question, hits, index)}"
    message = llm.create(purpose="general answer", system=system_prompt(today), messages=[{"role": "user", "content": content}])
    return finished_text(message)


def made_with(index: Index, today: date) -> str:
    """Everything beside the question that decides what an answer looks like. If any of it changes, the cache begins anew."""
    return fingerprint(index.version, system_prompt(today), FOR_EVERYBODY, AGENT_MODEL, AGENT_EFFORT, CHUNKS)

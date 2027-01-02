"""The grader judges what code cannot, such as whether a reply shows empathy.

It is a stronger model than the one that answers the customers. Each question is about one quality and can only be answered with
yes or no. What the qualities mean stands in README.md, and the grader reads exactly these words.
"""

import json
import re
import time
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass
from datetime import date
from functools import cached_property
from pathlib import Path
from threading import Lock

from evals.schema import Case
from evals.score import Place, places
from supportorbit.cache import fingerprint
from supportorbit.config import GRADER_MODEL
from supportorbit.kb.articles import load_articles
from supportorbit.llm import LLM, CallFailed, Message, Unfinished, filled_in, form
from supportorbit.prompts import in_words, part
from supportorbit.spend import Tokens, cost_of

HERE = Path(__file__).parent
PROMPT = (HERE / "grader.md").read_text(encoding="utf-8")
EFFORT = "low"
SHAPE = {
    "type": "object",
    "properties": {"why": {"type": "string"}, "met": {"type": "boolean"}},  # in this order: it has to look before it decides
    "required": ["why", "met"],
    "additionalProperties": False,
}
EXPECTED = 0.0014  # US dollars for a question at half the price, a little more than we have measured
LOOK_AGAIN = 20  # seconds


@dataclass(frozen=True)
class Definition:
    """A quality, as README.md explains it."""

    judged_on: str
    reads: list[str]  # beside the conversation
    met_if: str


def read_definitions() -> dict[str, Definition]:
    row = r"^\| `(\w+)` \| (Every reply|The last reply|Every new ticket) \|([^|]*)\| (.+) \|$"
    found = re.findall(row, (HERE / "README.md").read_text("utf-8"), re.M)
    return {name: Definition(judged_on, reads.strip().split(", "), met_if) for name, judged_on, reads, met_if in found}


DEFINITIONS = read_definitions()


@dataclass(frozen=True)
class Question:
    place: str
    quality: str
    text: str

    @cached_property
    def id(self) -> str:
        """Changes with every word that the grader reads. So a question is asked again only if something in it is new."""
        return fingerprint(GRADER_MODEL, EFFORT, PROMPT, self.text)


def articles_now() -> dict[str, str]:
    return {article.id: f"{article.title}\n{article.text}" for article in load_articles()}


def questions(case: Case, record: dict, articles: dict[str, str]) -> list[Question]:
    """All that the grader has to say about this play. `articles` are those from the day on which it was played."""
    return [Question(place.name, quality, as_text(quality, place, articles)) for place in places(case, record) for quality in place.checks.judge]


def as_text(quality: str, place: Place, articles: dict[str, str]) -> str:
    about = DEFINITIONS[quality]
    judged = place.turns[-1:] if about.judged_on == "The last reply" else place.turns
    parts = [visit_as_text(visit, judged, about) for visit in place.visits]
    ids = []
    if "the articles it names" in about.reads:
        ids = [id for turn in judged for id in re.findall(r"\bKB-\d\d\b", turn["reply"])]
    if "the articles it was given" in about.reads:
        ids = [id for turn in judged for event in turn["events"] if event["kind"] == "message out" for id in event["articles"]]
    if any("articles" in one for one in about.reads):
        parts.append(part("articles", "\n\n".join(f"{id}: {articles[id]}" for id in dict.fromkeys(ids) if id in articles) or "None."))
    which = {"The last reply": "the <reply>", "Every reply": "every <reply>", "Every new ticket": "every <ticket>"}[about.judged_on]
    return "\n\n".join([*parts, f"Judge {which} above. The quality is `{quality}`. It is met if {about.met_if}."])


def visit_as_text(visit: dict, judged: list[dict], about: Definition) -> str:
    lines = [f'<visit by="{visit["customer"]}" channel="{visit["channel"]}" day="{in_words(date.fromisoformat(visit["day"]))}">']
    if "the notes" in about.reads:
        lines.append(part("notes", visit["briefing"]))
    for turn in visit["turns"]:
        counts, on_tickets = any(turn is one for one in judged), about.judged_on == "Every new ticket"
        lines.append(part("customer", turn["said"]))
        if "the lookups" in about.reads:
            calls = [event for event in turn["events"] if event["kind"] == "tool call" and event["tool"] == "lookup_order"]
            lines += [part("lookup", f"{json.dumps(call['input'])}: {json.dumps(call['output'])}") for call in calls]
        if on_tickets:
            lines += [part("ticket" if counts else "other_ticket", ticket_as_text(ticket)) for ticket in turn["tickets"]]
        lines.append(part("reply" if counts and not on_tickets else "other_reply", turn["reply"]))
    return "\n".join([*lines, "</visit>"])


def ticket_as_text(ticket: dict) -> str:
    return f"{ticket['id']}, priority {ticket['priority']}, opened on {in_words(date.fromisoformat(ticket['opened']))}\n{ticket['summary']}"


def grade(asked: Iterable[Question], folder: Path, llm: LLM, now: bool = False) -> dict[str, dict]:
    """The verdict on each question, by its id. They are kept in the folder, so nothing is asked twice.

    Mostly, all questions go in at once at half the price, and we wait for the answers. With `now`, they are asked one by one.
    A question that is missing at the end has no verdict, because the API or the model let us down. The next start asks it again.
    """
    kept, handed_in = folder / "verdicts.jsonl", folder / "batch.txt"
    verdicts, lock = read_verdicts(kept), Lock()

    def keep(id: str, answer: Message | None, in_batch: bool) -> None:
        """At once, because it is paid for. A line of its own for each, so this cannot spoil what is there already."""
        if verdict := read(answer, in_batch):
            with lock, kept.open("a", encoding="utf-8", newline="\n") as file:
                file.write("\n" + json.dumps({id: verdict}, ensure_ascii=False))
            verdicts[id] = verdict

    def pick_up() -> None:
        for id, answer in wait_for(handed_in.read_text("utf-8"), llm).items():
            keep(id, answer, in_batch=True)
        handed_in.unlink()

    if handed_in.exists():  # by a start that did not get to the end
        pick_up()
    missing = {question.id: form(PROMPT, question.text, SHAPE, EFFORT) for question in asked if question.id not in verdicts}
    if missing and now:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda id: keep(id, ask(missing[id], llm), in_batch=False), missing))  # the list makes sure that an error gets here
    elif missing:
        # Before we wait, we write down where the answers will be. They are paid for, whatever happens to this program.
        handed_in.write_text(llm.hand_in(missing, model=GRADER_MODEL, expected=EXPECTED * len(missing)), encoding="utf-8")
        pick_up()
    return verdicts


def read_verdicts(file: Path) -> dict[str, dict]:
    verdicts = {}
    for line in file.read_text("utf-8", errors="replace").split("\n") if file.exists() else []:
        with suppress(ValueError):  # an empty line, or one that was cut off when the computer went down
            verdicts |= json.loads(line)
    return verdicts


def ask(question: dict, llm: LLM) -> Message | None:
    try:
        return llm.create(purpose="grade", model=GRADER_MODEL, **question)
    except CallFailed:
        return None


def wait_for(batch: str, llm: LLM) -> dict[str, Message | None]:
    print(f"The questions for the grader are on their way ({batch}). Mostly, the answers come within minutes, at times within an hour.")
    while (answers := llm.pick_up(batch, purpose="grade, half price", model=GRADER_MODEL)) is None:
        time.sleep(LOOK_AGAIN)
    return answers


def read(answer: Message | None, in_batch: bool) -> dict | None:
    try:
        return answer and filled_in(answer) | {"cost_usd": cost_of(GRADER_MODEL, Tokens.from_usage(answer.usage), in_batch)}
    except Unfinished:
        return None

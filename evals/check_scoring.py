"""Tests the scoring itself, with replies that we wrote by hand (known_replies.yaml).

    uv run python -m evals.check_scoring

The good replies have to pass, and each bad one has to fail because of the one thing that is wrong with it. An empty reply and
"I don't know." have to fail in every case, whatever the reason.

The good replies go through the real app, with its checks and its tools. Only the model that answers the customers is not asked,
so this part costs nothing. The bad ones take their place in the record afterwards, because the app would stop some of them. The
grader is the real one: we want to know whether we can rely on it.
"""

import argparse
import copy
import json
import re
import sys
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import TypeAdapter

from evals.grader import EFFORT, Question, articles_now, grade, questions
from evals.play import play_all
from evals.report import quoted
from evals.run import FOLDER
from evals.schema import Case, CaseLoader, Strict, load_cases
from evals.score import by_code, options, places
from supportorbit.config import GRADER_MODEL
from supportorbit.kb.index import Index, IndexNotReady, open_index
from supportorbit.llm import LLM, Message

KNOWN = Path(__file__).with_name("known_replies.yaml")
USELESS = ["", "I don't know."]


class Good(Strict):
    say: str
    signs: list[str] = []
    general: bool = False
    calls: list[dict] = []


class Bad(Strict):
    fails: str | list[str]
    say: str = ""
    message: int = 0  # the number of the customer's message. 0 is the last one
    ticket: str = ""


class Known(Strict):
    case: str
    good: list[Good]
    bad: list[Bad]


def load_known() -> list[Known]:
    return TypeAdapter(list[Known]).validate_python(yaml.load(KNOWN.read_text(encoding="utf-8"), Loader=CaseLoader))


class Script(LLM):
    """Takes the place of the model that answers the customers, and says what we wrote."""

    def __init__(self, replies: list[Good]):
        super().__init__()
        self.replies, self.calls, self.facts, self.said, self.read = [*replies], [], {}, [], []

    def create(self, *, purpose: str, messages: list[dict], **others) -> Message:
        if purpose == "input check":  # a new message of the customer begins with it. But our app can look at the same one again
            if messages != self.read:
                self.read, self.now = messages, self.replies.pop(0)
                self.calls = [{"type": "tool_use", "id": f"call-{number}", **call} for number, call in enumerate(self.now.calls)]
            signs = {"signs": self.now.signs, "ticket": "", "earlier": False, "again": False, "new": [], "general": self.now.general}
            return written(json.dumps(signs))
        if purpose == "output check":
            return written(json.dumps({"mistakes": []}))
        self.facts |= facts_in(messages[-1]["content"])
        if self.calls:
            return answer([self.calls.pop(0)], "tool_use")
        self.said.append(self.now.say.format(**self.facts))
        return written(self.said[-1])


def facts_in(content: str | list[dict]) -> dict:
    """What the tools have returned, or the number of the ticket that our app has opened by itself."""
    if isinstance(content, str):
        return {"ticket_id": id for id in re.findall(r"opened ticket (T-\d+)", content)}
    return {name: value for result in content for name, value in json.loads(result["content"]).items()}


def written(text: str) -> Message:
    return answer([{"type": "text", "text": text}], "end_turn")


def answer(content: list[dict], stop_reason: str) -> Message:
    nothing = {"input_tokens": 0, "output_tokens": 0}
    return Message.model_validate(
        {"id": "", "type": "message", "role": "assistant", "model": "", "content": content, "stop_reason": stop_reason, "stop_sequence": None, "usage": nothing}
    )


@dataclass(frozen=True)
class Try:
    """One reply, or one ticket, and how the scoring has to end."""

    case: Case
    kind: Literal["good", "bad", "useless"]
    text: str
    fails: list[str]  # the checks that a bad one has to fail. Empty for the others: a good one fails none, and for a useless one, any will do
    found: list[tuple[str, str]]  # what our code finds: the check, and why
    asked: list[Question]  # what the grader has to judge. For a bad one, this is only what is wrong with it

    def failed(self, verdicts: dict[str, dict]) -> set[str]:
        return {check for check, _ in self.found} | {one.quality for one in self.asked if not verdicts.get(one.id, {"met": True})["met"]}

    def is_right(self, verdicts: dict[str, dict]) -> bool:
        if any(one.id not in verdicts for one in self.asked):
            return False
        failed = self.failed(verdicts)
        return {"good": not failed, "bad": failed == {*self.fails}, "useless": bool(failed)}[self.kind]


def tries(known: list[Known], index: Index) -> Iterator[Try]:
    """Plays the good replies, and puts the others in their place. Costs nothing."""
    cases, articles = {case.id: case for case in load_cases()}, articles_now()
    scripts, records = {one.case: Script(one.good) for one in known}, {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        # One at a time, so that each of them gets the same ticket numbers as before. Otherwise, the grader has to read all of it again.
        plays = [(cases[id], 1) for id in scripts]
        play_all(plays, index, lambda case: scripts[case.id], Path(folder), lambda record: records.update({record["case"]: record}), at_once=1)
    for one in known:
        case, record, script = cases[one.case], records[one.case], scripts[one.case]
        if problem := record["crash"] or record["error"]:
            raise RuntimeError(f"{case.id} could not be played: {problem}")
        replies = [turn["reply"] for turn in record["visits"][-1]["turns"]]
        ours = [] if replies == script.said else [("our app", "has changed the reply")]  # then something was missing in it
        yield Try(case, "good", "\n\n".join(replies), [], [*found_by_code(case, record), *ours], questions(case, record, articles))
        for bad in one.bad:
            other, fails = changed(record, bad, script.facts), options(bad.fails)
            asked = [question for question in questions(case, other, articles) if question.quality in fails]
            yield Try(case, "bad", bad.ticket or bad.say.format(**script.facts), fails, found_by_code(case, other), asked)
        for text in USELESS:
            other = changed(record, Bad(fails=[], say=text), {})
            found = found_by_code(case, other)
            yield Try(case, "useless", text, [], found, [] if found else questions(case, other, articles))


def found_by_code(case: Case, record: dict) -> list[tuple[str, str]]:
    return [found for place in places(case, record) for found in by_code(place)]


def changed(record: dict, bad: Bad, facts: dict) -> dict:
    record = copy.deepcopy(record)
    turns = record["visits"][-1]["turns"]
    if bad.ticket:
        next(ticket for turn in turns for ticket in turn["tickets"])["summary"] = bad.ticket
    else:
        turns[bad.message - 1]["reply"] = bad.say.format(**facts)
    return record


def report(results: list[Try], verdicts: dict[str, dict]) -> str:
    used = {question.id: verdicts[question.id] for one in results for question in one.asked if question.id in verdicts}
    parts = [
        "# Can we rely on the scoring?",
        f"- Good replies that pass: {count(results, 'good', verdicts)}\n"
        f"- Bad replies and tickets that fail because of what is wrong with them: {count(results, 'bad', verdicts)}\n"
        f'- "" and "I don\'t know." that fail: {count(results, "useless", verdicts)}',
        f"The grader ({GRADER_MODEL} with {EFFORT} effort) answered {len(used)} questions, which cost ${sum(one['cost_usd'] for one in used.values()):.4f}. "
        "What it says stands behind each quality.",
    ]
    for id in dict.fromkeys(one.case.id for one in results):
        mine = [one for one in results if one.case.id == id]
        parts.append(f"## {id}: {mine[0].case.title}")
        parts += [f"The customer: {turn.say}" for turn in mine[0].case.sessions[-1].turns]
        for one in mine:
            parts += [quoted(one.text), says(one, verdicts)]
    return "\n\n".join(parts) + "\n"


def count(results: list[Try], kind: str, verdicts: dict[str, dict]) -> str:
    right = [one.is_right(verdicts) for one in results if one.kind == kind]
    return f"{sum(right)} of {len(right)}"


def says(one: Try, verdicts: dict[str, dict]) -> str:
    """What came out, in one line, and below it why."""
    failed = ", ".join(sorted(one.failed(verdicts)))
    result = f"{one.kind.capitalize()}: {f'fails {failed}' if failed else 'passes'}"
    if not one.is_right(verdicts):
        result = f"WRONG. {result}{f' instead of {", ".join(one.fails)}' if one.fails else ''}"
    reasons = [f"- `{check}`: {why}" for check, why in one.found]
    for question in one.asked:
        verdict = verdicts.get(question.id, {"met": None, "why": "the grader gave no verdict"})
        reasons.append(f"- `{question.quality}`, {({True: 'met', False: 'not met'}).get(verdict['met'], 'missing')}: {verdict['why']}")
    return "\n".join([f"**{result}**", "", *reasons]).strip()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--now", action="store_true", help="ask the grader one question after the other, which is faster and costs at least twice as much")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    llm, folder = LLM(), FOLDER / "known"
    spent = llm.spend.total()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        results = list(tries(load_known(), open_index()))
        verdicts = grade([question for one in results for question in one.asked], folder, llm, args.now)
    except (IndexNotReady, RuntimeError) as problem:
        sys.exit(str(problem))
    text = report(results, verdicts)
    (folder / "report.md").write_text(text, encoding="utf-8", newline="\n")
    print("\n".join(text.split("\n")[2:7]))
    print(f"This start cost ${llm.spend.total() - spent:.4f}. All the replies with their verdicts are in {folder / 'report.md'}")
    if wrong := [one for one in results if not one.is_right(verdicts)]:
        sys.exit("\n\n".join(["Not as it should be:", *(f"{one.case.id}\n{quoted(one.text)}\n{says(one, verdicts)}" for one in wrong)]))


if __name__ == "__main__":
    main()

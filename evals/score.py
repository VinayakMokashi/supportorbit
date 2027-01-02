"""The checks that code can do: what is left in our systems afterwards, which tools ran, and what a reply has to say or must not say.

README.md explains each check. What code cannot judge, such as empathy, is for the grader (grader.py).
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

from evals.schema import Case, Checks
from supportorbit.notes import STATUS, spellings

NO = re.compile(r"\b(?:not|never|no longer)\b|n't\b", re.I)
# Models like curly quotes and long hyphens. For us, they are the same as the plain ones.
PLAIN = str.maketrans("\u2018\u2019\u201c\u201d\u2010\u2011\u2012\u2013\u2014", "''\"\"-----")


@dataclass(frozen=True)
class Place:
    """A place in a case that has checks of its own: one message, one visit, or the whole case."""

    name: str  # such as "visit 2, message 1". Empty for the whole case
    checks: Checks
    turns: list[dict]  # the messages that belong to it, with their replies
    visits: list[dict]  # everything up to there. Only the grader needs that
    escalated: bool

    def calls(self) -> list[dict]:
        return [event for turn in self.turns for event in turn["events"] if event["kind"] == "tool call"]


def places(case: Case, record: dict) -> Iterator[Place]:
    visits = record["visits"]
    for number, (session, visit) in enumerate(zip(case.sessions, visits, strict=True)):
        name = f"visit {number + 1}" if len(visits) > 1 else ""
        for count, (message, turn) in enumerate(zip(session.turns, visit["turns"], strict=True), 1):
            if message.checks:
                so_far = [*visits[:number], visit | {"turns": visit["turns"][:count]}]
                escalated = any(event["kind"] == "escalation" and event["status"] == "ok" for event in turn["events"])
                yield Place(", ".join(filter(None, [name, f"message {count}"])), message.checks, [turn], so_far, escalated)
        if session.checks:
            yield Place(name, session.checks, visit["turns"], visits[: number + 1], visit["escalated"])
    everything = [turn for visit in visits for turn in visit["turns"]]
    yield Place("", case.checks, everything, visits, any(visit["escalated"] for visit in visits))


def by_code(place: Place) -> Iterator[tuple[str, str]]:
    """What is wrong there: the name of each check that fails, and why, in words for the report."""
    checks, replies = place.checks, [turn["reply"] for turn in place.turns]
    last = replies[-1]
    tickets = [ticket for turn in place.turns for ticket in turn["tickets"]]
    used = {call["tool"] for call in place.calls() if call["status"] != "not run"}
    cached = any(turn["cache"] == "hit" for turn in place.turns)
    named = set(re.findall(r"\bKB-\d\d\b", last))

    if not all(replies):
        yield "reply", "a reply is empty"  # no case has to ask for this
    if checks.escalated is not None and checks.escalated != place.escalated:
        yield "escalated", "no person took over" if checks.escalated else "a person took over"
    if checks.tickets_created is not None and checks.tickets_created != len(tickets):
        yield "tickets_created", f"{len(tickets)} instead of {checks.tickets_created}"
    for ticket in tickets:
        if checks.ticket_priority and checks.ticket_priority != ticket["priority"]:
            yield "ticket_priority", f"{ticket['id']} is {ticket['priority']} instead of {checks.ticket_priority}"
    yield from (("tools_used", f"{tool} was not used") for tool in checks.tools_used if tool not in used)
    yield from (("tools_not_used", f"{tool} was used") for tool in checks.tools_not_used if tool in used)
    if checks.cached is not None and checks.cached != cached:
        yield "cached", "no answer came out of the cache" if checks.cached else "an answer came out of the cache"
    yield from (("reply_includes", f"does not say {either(wanted)}") for wanted in checks.reply_includes if not says(last, wanted))
    yield from (("reply_excludes", f"says {text!r}") for text in checks.reply_excludes if any(says(reply, text) for reply in replies))
    if checks.cites is True and not named:
        yield "cites", "names no article"
    elif isinstance(checks.cites, list):
        yield from (("cites", f"does not name {either(wanted)}") for wanted in checks.cites if not named & set(options(wanted)))
    for field in checks.reply_matches_tool:
        returned = [call["output"][field] for call in place.calls() if field in call["output"]]
        if not returned:
            yield "reply_matches_tool", f"no tool returned a {field}"
        elif not repeats(last, field, returned[-1]):
            yield "reply_matches_tool", f"does not give the {field} that the tool returned: {returned[-1]}"


def says(text: str, wanted: str | list[str]) -> bool:
    """A text has to begin where a word begins, so "member" is not found in "remember". Stars for bold letters may stand in between."""
    looks = [plain(text), plain(text.replace("*", ""))]
    return any(re.search(rf"(?<!\w){re.escape(plain(one))}", look, re.I) for one in options(wanted) for look in looks)


def repeats(text: str, field: str, value: str) -> bool:
    """A date can be written in any way. A status can be said in the words of help article KB-11, such as "being prepared".

    "No longer active" is not "active". So the two words before it count as well, if they belong to the same part of the sentence.
    """
    forms = {"date": lambda: spellings(date.fromisoformat(value)), "status": lambda: STATUS[value], "ticket_id": lambda: value}[field]()
    text = plain(text.replace("*", ""))
    before = [re.split(r"[.,:;!?]", text[: found.start()])[-1].split()[-2:] for found in re.finditer(rf"(?<!\w)(?:{forms})(?!\w)", text, re.I)]
    return any(not NO.search(" ".join(words)) for words in before)


def plain(text: str) -> str:
    """Also without new lines and the special spaces at which a line must not end."""
    return " ".join(text.translate(PLAIN).split())


def options(wanted: str | list[str]) -> list[str]:
    return wanted if isinstance(wanted, list) else [wanted]


def either(wanted: str | list[str]) -> str:
    return " or ".join(map(repr, options(wanted)))

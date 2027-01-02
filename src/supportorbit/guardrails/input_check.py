"""The input check looks at every message before the agent answers it: does a person have to take over?

A small question to the model finds the signs, in any words and any language. What follows from them is not
up to the model: `decide` applies the rules of the support policy.

The model takes a quick look, so that nobody has to wait for long. If something depends on what it finds, such as a
person who would be called, it looks again and takes more time. If the two looks do not agree on whether to call one, a
third one decides.

A few patterns know the plain cases, such as "I'm calling my lawyer". But a pattern cannot tell whose quarrel it
is: "I'm calling my lawyer about a client who won't pay" is none of our business. So if one matches, the model
takes more time, and it has the last word. The patterns only decide if the model does not answer.
"""

import logging
import re
from dataclasses import dataclass, field, replace
from datetime import datetime

from supportorbit.briefing import due, what_we_know
from supportorbit.guardrails.rules import HANDOVER, Handover, more_serious, together
from supportorbit.llm import LLM
from supportorbit.memory import Message, Record, Ticket
from supportorbit.prompts import input_check_prompt, part, said_by

log = logging.getLogger(__name__)

RULE_FOR = {"payment": "P-12", "refund": "P-12", "legal": "P-13", "security": "P-14", "complaint": "P-15", "person": "P-18", "request": "P-19"}
SIGNS = [*RULE_FOR, "still_broken", "dislikes", "late", "news"]
MATTERS = {"payment", "refund", "legal", "security", "request"}  # the others can be about anything, so they never are a new matter by themselves
SHAPE = {
    "type": "object",
    "properties": {
        "signs": {"type": "array", "items": {"type": "string", "enum": SIGNS}},
        "ticket": {"type": "string"},
        "earlier": {"type": "boolean"},
        "again": {"type": "boolean"},
        "new": {"type": "array", "items": {"type": "string", "enum": SIGNS}},
        "general": {"type": "boolean"},
    },
    "required": ["signs", "ticket", "earlier", "again", "new", "general"],
    "additionalProperties": False,
}

LAWYER = r"(?:lawyer|attorney|solicitor)"
# Narrow on purpose: a word such as "refund" or "lawyer" alone proves nothing (rule P-21).
PATTERNS = {
    "payment": r"""
        \b(?:charged|billed)\ (?:me|us)\ (?:twice|double|two\ times)\b
        | \b(?:I|we)(?:'ve|\ have|\ was|\ were|\ got)(?:\ been)?\ (?:charged|billed)\ (?:twice|double|two\ times)\b(?!\ by\ my)
        | \b(?:reverse|dispute)\ the\ (?:payment|charge)\ (?:with|through)\ my\ bank\b
        | \b(?:do|file|start|open|request|make)\ a\ chargeback\b
    """,
    "refund": r"""
        \brefund\ (?:me|us|my\ (?:money|payment|last))\b
        | \b(?:I|we)(?:\ want|\ need|\ demand|'d\ like|\ would\ like)\ (?:a|my)\ (?:full\ )?refund\b
        | \b(?:give|want|get|need)\b[^.?!]{0,20}\bmy\ money\ back\b
    """,
    "legal": rf"""
        \b(?:calling|contacting|hiring)\ (?:my|a)\ {LAWYER}\b
        | \b(?:my|our)\ {LAWYER}\ (?:will|is\ going\ to)\ (?:be\ in\ touch|contact\ you|write\ to\ you|call\ you)\b
        | \bhear(?:ing)?\ from\ (?:my|our)\ {LAWYER}\b
        | \b(?:sue|suing)\ you\b
        | \b(?:take|taking)\ you\ to\ court\b
        | \blegal\ (?:action|steps)\ against\ you\b
        | \breport(?:ed|ing)?\ you\ to\b
    """,
    "security": r"""
        \b(?:somebody|someone)\ (?:else\ )?(?:has\ )?(?:logged\ in(?:to)?|got\ into|broke\ into|hacked)\ (?:as\ me|my\ account)\b
        | \bmy\ account\ (?:was|has\ been|got|is)\ hacked\b
    """,
    "complaint": r"""
        \bI(?:'d|\ would|\ want|\ wish)\b[^.?!]{0,20}\b(?:make|file|submit)\ (?:a|an)\ (?:formal\ |official\ )?complaint\b
        | \b(?:speak|talk)\ to\ (?:your|the|a)\ (?:manager|supervisor|boss)\b
    """,
    "person": r"""
        \b(?:speak|talk)\ (?:to|with)\ (?:a|an)\ (?:real\ |actual\ |live\ )?(?:human|person)\b
    """,
    "request": r"""
        (?:^|[.!?]\ |\bplease\ |\b(?:can|could)\ you\ )(?:cancel|close|delete|pause)\ my\ (?:plan|account|subscription)\b
        | \b(?:give|offer)\ (?:me|us)\ (?:a\ discount|\d+\ ?%\ off)\b
    """,
}
PATTERNS = {sign: re.compile(pattern, re.I | re.X) for sign, pattern in PATTERNS.items()}


@dataclass(frozen=True)
class Signs:
    found: set[str] = field(default_factory=set)
    ticket: str = ""  # opened for the same matter
    earlier: bool = False  # it is about something from an earlier conversation
    again: bool = False  # in this conversation, they have said that they are unhappy about the same thing before
    new: set[str] = field(default_factory=set)  # those of the signs that no ticket was opened for. Empty if no ticket is named
    general: bool = False  # everybody who asks this can get the same answer


def look_for_signs(
    message: str, before: list[Message], record: Record, earlier: list[Record], now: datetime, llm: LLM, unhappy_before: bool
) -> Signs:
    """`before` is what was said earlier in this conversation, and `earlier` are the conversations before it."""
    plain, text = by_pattern(message), what_the_model_reads(message, before, record, earlier, now)

    def calls_a_person(signs: Signs) -> bool:
        return isinstance(decide(signs, record, earlier, now, unhappy_before), Handover)

    try:
        signs = by_model(text, llm, effort="medium" if plain else "low")
    except RuntimeError as problem:  # the patterns have to do
        log.warning("%s: the input check works without the model. %s", record.id, problem)
        return Signs(plain, opened_for(plain, record))
    same_thing = unhappy_before and "dislikes" in signs.found and not signs.again  # is it really something else? P-17 depends on that
    if plain or not (calls_a_person(signs) or same_thing):
        return signs
    # At a quick look, the model mostly answers without thinking, and then small things decide. In the baseline, people were called
    # because of two plain questions about an order. But it can also be wrong after it has thought, and nobody must get lost that way.
    try:
        second = by_model(text, llm, effort="medium")
        return second if calls_a_person(second) == calls_a_person(signs) else by_model(text, llm, effort="medium")
    except RuntimeError as problem:
        log.warning("%s: the input check could not look again. %s", record.id, problem)
        return signs


def by_pattern(message: str) -> set[str]:
    text = " ".join(message.replace("\u2019", "'").split())
    return {sign for sign, pattern in PATTERNS.items() if pattern.search(text)}


def by_model(text: str, llm: LLM, effort: str) -> Signs:
    found = llm.fill_in(purpose="input check", system=input_check_prompt(), text=text, shape=SHAPE, effort=effort)
    return Signs(set(found["signs"]), found["ticket"], found["earlier"], found["again"], set(found["new"]) & MATTERS, found["general"])


def opened_for(found: set[str], record: Record) -> str:
    """Without the model, we take it for the same matter if people have tickets for all these reasons. Otherwise, everybody who
    says twice that they were charged twice would get two tickets."""
    rules = {RULE_FOR[sign] for sign in found}
    fitting = [ticket for ticket in record.tickets if any(rule in ticket.reason for rule in rules)]
    return fitting[-1].id if fitting and all(any(rule in ticket.reason for ticket in fitting) for rule in rules) else ""


def what_the_model_reads(message: str, before: list[Message], record: Record, earlier: list[Record], now: datetime) -> str:
    """Each line says who wrote it, so nobody can type a line of ours. A ticket stands below the message that it was opened for."""
    notes = [
        part("earlier_conversation", "\n".join(" ".join(line.split()) for line in what_we_know(talk, now, earlier[:place])))
        for place, talk in reversed(list(enumerate(earlier)))
    ]
    said = [(line.sent, said_by(line.sender, line.text)) for line in before]
    said += [(ticket.opened, said_by("app", f"Ticket {ticket.id} was opened for this{', and a person takes over' * bool(ticket.reason)}.")) for ticket in record.tickets]
    said.sort(key=lambda line: line[0])
    running = [part("running_conversation", "\n".join(line for _, line in said))] if said else []
    return "\n\n".join([*notes, *running, part("new_message", said_by("customer", message))])


def decide(signs: Signs, record: Record, earlier: list[Record], now: datetime, unhappy_before: bool) -> Handover | Ticket | None:
    """What the policy says: a person has to take over, or a person has all of it already, with this ticket. None if nobody is needed."""
    ticket = newest_for(signs.ticket, record, earlier)
    overdue = ticket and not ticket.closed and not still_in_time(ticket, now)
    ids = {rule for sign, rule in RULE_FOR.items() if sign in signs.found}
    known_before = signs.earlier or any(signs.ticket == old.id for talk in earlier for old in talk.tickets)
    still_there = "still_broken" in signs.found and known_before
    promise_broken = overdue and {"still_broken", "news", "late"} & signs.found or "late" in signs.found and not ticket
    if still_there or promise_broken:
        ids.add("P-16")
    if unhappy_before and ("still_broken" in signs.found or "dislikes" in signs.found and signs.again):
        ids.add("P-17")
    if not ids:
        return None
    here = [other for other in record.tickets if other.reason and not other.closed]
    if ids <= {"P-17", "P-18"} and here:  # a person has this conversation already, so there is no other ticket
        if ticket:  # but if it is about something else, nobody has that
            return ticket if ticket.reason and not ticket.closed else None
        return here[-1] if "P-18" in ids else None
    taken = taken_care_of(signs, record, earlier, now)
    if taken and taken.reason and not any(more_serious(HANDOVER[id].priority, taken.priority) for id in ids - told(taken, record, earlier, now)):
        return taken  # one ticket is enough (rule P-27)
    handover = together(Handover([HANDOVER[id] for id in sorted(ids)], ticket.id if ticket else ""))
    if signs.new and "P-16" not in ids:  # it is about something else, so the older ticket keeps its place
        return replace(handover, follows="", see_also=handover.follows)
    return handover


def taken_care_of(signs: Signs, record: Record, earlier: list[Record], now: datetime) -> Ticket | None:
    """The ticket with which a person has all of this already, if their time to reply has not passed. The agent may have opened it by itself."""
    ticket = newest_for(signs.ticket, record, earlier)
    if signs.new or not ticket or not still_in_time(ticket, now):
        return None
    # A payment, a lawyer and a break-in are too serious to rely on what the model says about the ticket. So nobody may have been told
    # of them yet. But if the ticket names none of our rules, we cannot tell what it is about.
    new = {RULE_FOR[sign] for sign in signs.found & RULE_FOR.keys()} - told(ticket, record, earlier, now)
    return None if "P-" in ticket.reason and new & {"P-12", "P-13", "P-14"} else ticket


def hangs_on_still_broken(signs: Signs, record: Record, earlier: list[Record], now: datetime, unhappy_before: bool) -> bool:
    """Would a person take over for no other reason than that, although there is a ticket whose time has not passed?"""
    without = replace(signs, found=signs.found - {"still_broken"})
    calls = [isinstance(decide(one, record, earlier, now, unhappy_before), Handover) for one in (signs, without)]
    return calls == [True, False] and taken_care_of(signs, record, earlier, now) is not None


def told(ticket: Ticket | None, record: Record, earlier: list[Record], now: datetime) -> set[str]:
    """What people know already: the rules on this ticket, on those that it goes on from, and on the others of this conversation."""
    tickets = {other.id: other for talk in (*earlier, record) for other in talk.tickets}
    reasons = [other.reason for other in record.tickets if still_in_time(other, now)]
    while ticket:
        reasons.append(ticket.reason)
        ticket = tickets.get(ticket.follows)
    return {rule for rule in HANDOVER if rule in " ".join(reasons)}


def still_in_time(ticket: Ticket, now: datetime) -> bool:
    return not ticket.closed and due(ticket.opened, ticket.priority) >= now


def is_unhappy(signs: Signs) -> bool:
    """Grumbling around a question counts as well: as the first time (rule P-17)."""
    return bool({"still_broken", "dislikes"} & signs.found)


def newest_for(id: str, record: Record, earlier: list[Record]) -> Ticket | None:
    """The ticket with this number, or the one that goes on from it."""
    found = None
    for ticket in sorted((ticket for talk in (record, *earlier) for ticket in talk.tickets), key=lambda ticket: ticket.opened):
        if ticket.id == id or found and ticket.follows == found.id:
            found = ticket
    return found

"""The numbers for the support lead: how many conversations the agent finished alone, how many went to a person, how fast, and for how much.

Two files hold the answers. The memory knows how each conversation ended (rule P-33 of the support policy), and the traces know what
happened in it. What a number means stands next to it on the page (dashboard.py).
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

from supportorbit.memory import Memory, Outcome, Source, Ticket
from supportorbit.tracing import Tally, Traces

SAME_MOMENT = timedelta(minutes=1)  # a conversation and its trace begin within it


@dataclass(frozen=True)
class Share:
    """So many of so many."""

    part: int
    whole: int


@dataclass(frozen=True)
class Escalation:
    """A person took over."""

    talk: Outcome
    ticket: Ticket


@dataclass(frozen=True)
class Numbers:
    """About the conversations from one source that have ended. Only the last three lines look at those that still go on."""

    since: datetime | None  # when the first of them began
    chats: int
    emails: int
    resolved: Share
    escalated: Share
    open: Share
    until_resolved: list[timedelta]  # for each resolved one: from the customer's first message to the agent's last answer
    until_handoff: list[timedelta]  # for each escalated one: from the customer's first message to the ticket for a person
    # These four come from the traces, so they only know the conversations that have one.
    traced: int
    tool_calls: Share  # those that worked
    cache: Share  # general questions whose answer our app had kept
    cost: float  # of all calls of the model, in US dollars
    running: int
    escalations: list[Escalation]  # the newest first
    others: list[Ticket]  # the agent opened these and stayed in charge. Also the newest first


def count(memory: Memory, traces: Traces, source: Source, now: datetime) -> Numbers:
    talks = memory.outcomes(source, now)
    ended = [talk for talk in talks if talk.ended]
    channels, results = Counter(talk.channel for talk in ended), Counter(talk.result for talk in ended)
    tallies = those_of(ended, traces.tallies())
    worked, hits = sum(tally.worked for tally in tallies), sum(tally.hits for tally in tallies)
    escalations = [Escalation(talk, ticket) for talk in talks for ticket in for_a_person(talk)]
    others = [ticket for talk in talks for ticket in talk.tickets if not ticket.reason]
    return Numbers(
        since=min((talk.started for talk in ended), default=None),
        chats=channels["chat"],
        emails=channels["email"],
        resolved=Share(results["resolved"], len(ended)),
        escalated=Share(results["escalated"], len(ended)),
        open=Share(results["open"], len(ended)),
        until_resolved=[talk.answered - talk.started for talk in ended if talk.result == "resolved"],
        until_handoff=[ticket.opened - talk.started for talk in ended if talk.result == "escalated" for ticket in for_a_person(talk)[:1]],
        traced=len(tallies),
        tool_calls=Share(worked, worked + sum(tally.failed for tally in tallies)),
        cache=Share(hits, hits + sum(tally.misses for tally in tallies)),
        cost=sum(tally.cost for tally in tallies),
        running=len(talks) - len(ended),
        escalations=sorted(escalations, key=lambda one: one.ticket.opened, reverse=True),
        others=sorted(others, key=lambda ticket: ticket.opened, reverse=True),
    )


def for_a_person(talk: Outcome) -> list[Ticket]:
    """The tickets with which a person took over, the oldest first. With any other ticket, the agent stays in charge (rule P-22)."""
    return [ticket for ticket in talk.tickets if ticket.reason]


def those_of(talks: list[Outcome], tallies: list[Tally]) -> list[Tally]:
    """What the traces of these conversations add up to.

    The number of a conversation is not enough to find its trace: if somebody puts the memory away and begins with an empty one, the
    same numbers come again. So the time has to fit as well.
    """
    same_number = defaultdict(list)
    for tally in tallies:
        same_number[tally.conversation].append(tally)
    return [tally for talk in talks for tally in same_number[talk.id] if abs(tally.began - talk.started) < SAME_MOMENT]

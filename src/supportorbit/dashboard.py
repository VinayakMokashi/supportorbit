"""What the support lead sees: the numbers from metrics.py, and next to each one what it means.

This is HTML, and nothing makes it harmless later on. So whatever comes out of a database goes through `escape`.
"""

from collections.abc import Iterator
from datetime import datetime, timedelta
from html import escape
from statistics import median

from supportorbit.memory import Source, Ticket
from supportorbit.metrics import Escalation, Numbers, Share

SOURCES: dict[Source, tuple[str, str]] = {  # without the made-up past, because our agent never answered anybody there
    "live": ("Live sessions", "Somebody has written to the assistant, on this page or from the command line."),
    "test": (
        "Test runs",
        "We have asked the assistant something to try it out. Our eval cases are not among them: their results stand in the eval reports.",
    ),
    "replay": (
        "Replays",
        "The customers of our made-up conversations have written the same once more, and the assistant has answered them anew. "
        "Their next message always comes at once, so everything is faster than with real people.",
    ),
}
ENDED = (
    "Only conversations that are over count here. That is when the customer ends one or begins another, or when nobody has "
    "written for 24 hours."
)
NOTHING = "–"  # there is nothing to count yet
NOT_NOW = "<p>These numbers cannot be counted right now. Please go back to the chat, and open this tab again in a minute. Our log says what went wrong.</p>"
NEWEST = 10  # so many escalations stand in the list
STYLE = """
#numbers { font-size: 15px; line-height: 1.5; }
#numbers h2 { margin: 0; font-size: 15px; font-weight: 600; }
#numbers p { margin: 0; }
#numbers .tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 16px 0; }
#numbers section { padding: 14px 16px; border: 1px solid var(--border-color-primary); border-radius: 8px; }
#numbers .value { font-size: 34px; font-weight: 600; line-height: 1.4; }
#numbers .meaning { margin-top: 8px; font-size: 13px; }
#numbers .list { margin-top: 24px; }
#numbers .table { overflow-x: auto; }
#numbers table { width: 100%; margin-top: 8px; border-collapse: collapse; }
#numbers table, #numbers tr { border: 0; }
#numbers th, #numbers td { padding: 6px 16px 6px 0; border: 0; border-bottom: 1px solid var(--border-color-primary); text-align: left; vertical-align: top; }
#numbers td:first-child { white-space: nowrap; font-variant-numeric: tabular-nums; }
@media (max-width: 1000px) { #numbers .tiles { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 560px) { #numbers .tiles { grid-template-columns: 1fr; } }
"""


def as_html(numbers: Numbers, source: Source, now: datetime) -> str:
    _, meaning = SOURCES[source]
    intro = f"{meaning} {ENDED} Counted on {now.day} {now:%B %Y at %H:%M} UTC."
    return (
        f'<p>{escape(intro)}</p><div class="tiles">{"".join(tiles(numbers))}</div>{"".join(remarks(numbers))}'
        f"{recent(numbers.escalations)}{stayed_in_charge(numbers.others)}"
    )


def tiles(numbers: Numbers) -> Iterator[str]:
    ended = numbers.resolved.whole
    since = f"Since {numbers.since.day} {numbers.since:%B %Y}. " if numbers.since else ""
    running = f"{numbers.running} more {'is' if numbers.running == 1 else 'are'} still going on." if numbers.running else "No other one is going on right now."
    yield tile("Conversations", str(ended), f"{numbers.chats} by chat, {numbers.emails} by email", since + running)
    yield tile(
        "Resolution rate",
        percent(numbers.resolved),
        f"{numbers.resolved.part} of {many(ended, 'conversation')}",
        "The assistant finished these alone, without a ticket. That counts even if the customer has not said that it helped, or only "
        "asked for news about an older ticket.",
    )
    yield tile(
        "Escalation rate",
        percent(numbers.escalated),
        f"{numbers.escalated.part} of {many(ended, 'conversation')}",
        "In these, a person took over at some point.",
    )
    yield tile(
        "Tool-call success rate",
        percent(numbers.tool_calls),
        f"{numbers.tool_calls.part} of {many(numbers.tool_calls.whole, 'call')}",
        "Each call looks up an order or opens a ticket. “There is no such order” is an answer as well, so it counts as a success.",
    )
    yield tile(
        "Time to resolution",
        typical(numbers.until_resolved),
        f"median of {many(len(numbers.until_resolved), 'resolved conversation')}",
        "From the customer's first message to the assistant's last answer. Median means: as many were faster as were slower.",
    )
    yield tile(
        "Time to handoff",
        typical(numbers.until_handoff),
        f"median of {many(len(numbers.until_handoff), 'escalated conversation')}",
        "From the customer's first message to the ticket for the person who takes over.",
    )
    yield tile(
        "Cache hit rate",
        percent(numbers.cache),
        f"{numbers.cache.part} of {many(numbers.cache.whole, 'general question')}",
        "These are questions that are the same for everybody. If somebody has asked the same on that day already, our app still has the answer.",
    )
    yield tile(
        "Cost per conversation",
        cents(numbers.cost / numbers.traced) if numbers.traced else NOTHING,
        f"{cents(numbers.cost)} for {many(numbers.traced, 'conversation')}",
        "What we pay for the AI model: for the answers, for our checks, and for the notes about the conversation.",
    )


def tile(name: str, value: str, of: str, meaning: str) -> str:
    return f'<section><h2>{escape(name)}</h2><p class="value">{escape(value)}</p><p>{escape(of)}</p><p class="meaning">{escape(meaning)}</p></section>'


def remarks(numbers: Numbers) -> Iterator[str]:
    """Why the two rates do not make 100% together, and what some of the numbers leave out."""
    left, missing = numbers.open.part, numbers.resolved.whole - numbers.traced
    if left:
        text = f"{many(left, 'conversation')} ended open: no person took over, but the assistant opened a ticket, or a question was left without an answer."
        yield f"<p>{escape(text)}</p>"
    if missing:  # from before Step 24, or nobody could save it
        text = f"{many(missing, 'conversation')} left no trace, and only the traces know about the tool calls, the cache and the costs."
        yield f"<p>{escape(text)}</p>"


def recent(escalations: list[Escalation]) -> str:
    shown = [line(one) for one in escalations[:NEWEST]]
    if not shown:
        return '<h2 class="list">Recent escalations</h2><p>No person has had to take over yet.</p>'
    order = f"The newest {NEWEST} of {len(escalations)}." if len(escalations) > NEWEST else "The newest first."
    names = "".join(f'<th scope="col">{name}</th>' for name in ("Time (UTC)", "Customer", "Why a person took over", "Priority", "Ticket", "Conversation"))
    return (
        f'<h2 class="list">Recent escalations</h2><p>{order} Conversations that are still going on are in this list, too. Codes such as P-12 are rules in our support policy.</p>'
        f'<div class="table"><table><thead><tr>{names}</tr></thead><tbody>{"".join(shown)}</tbody></table></div>'
    )


def stayed_in_charge(tickets: list[Ticket]) -> str:
    """Without this sentence, somebody who looks for one of these tickets in the list would think that it got lost."""
    if not tickets:
        return ""
    older = f", and {len(tickets) - NEWEST} older" * (len(tickets) > NEWEST)
    text = f"The assistant also opened {many(len(tickets), 'ticket')} for our team and stayed in charge: {', '.join(ticket.id for ticket in tickets[:NEWEST])}{older}."
    return f'<p class="list">{escape(text)}</p>'


def line(one: Escalation) -> str:
    """Nobody has checked who writes from an unknown address. So it does not stand here: it could belong to somebody who never wrote to us."""
    opened, talk = one.ticket.opened, one.talk
    cells = (
        f"{opened.day} {opened:%b %Y, %H:%M}",
        talk.name or "Unknown address",
        one.ticket.reason,
        one.ticket.priority,
        one.ticket.id,
        f"{talk.id}, {talk.channel}" + ", still going on" * (talk.ended is None),
    )
    return f"<tr>{''.join(f'<td>{escape(cell)}</td>' for cell in cells)}</tr>"


def percent(share: Share) -> str:
    """Without decimals. But 249 of 250 are not 100%, and 1 of 250 is not 0%."""
    if not share.whole:
        return NOTHING
    if share.part in (0, share.whole):
        return f"{100 * share.part // share.whole}%"
    return f"{min(max(round(100 * share.part / share.whole), 1), 99)}%"


def typical(times: list[timedelta]) -> str:
    """Such as 4.2 s, 35 s, 3 min 5 s or 2 h 10 min."""
    if not times:
        return NOTHING
    exactly = median(times).total_seconds()
    minutes, seconds = divmod(round(exactly), 60)
    if minutes >= 60:
        return f"{minutes // 60} h {minutes % 60} min"
    if minutes:
        return f"{minutes} min {seconds} s"
    return f"{exactly:.1f} s" if exactly < 10 else f"{seconds} s"


def cents(dollars: float) -> str:
    return f"{100 * dollars:.2f} cents"


def many(number: int, what: str) -> str:
    return f"{number} {what}{'s' * (number != 1)}"

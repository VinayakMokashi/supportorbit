"""What the agent gets to read before a customer's first message: who is writing, and what happened before."""

import re
from datetime import datetime, timedelta

from supportorbit.memory import Channel, Message, Person, Record, Ticket
from supportorbit.prompts import in_words, said_by
from supportorbit.tools import REPLY_WITHIN

UNKNOWN_SENDER = (
    "This email comes from an address that is not on any account, so we do not know who is writing. Give general "
    "answers only, and say nothing about an account, an order or an earlier conversation. If the customer needs that, "
    "ask them to write from the address on their account, or to sign in to chat. If something is a matter for a person, "
    "pass it on as usual."
)
NO_HISTORY = (
    "This is the first conversation that we have on record. If the customer mentions an earlier one, say that you "
    "cannot find it, and ask what it was about."
)
NOTES = (
    "Below are our notes on this customer's earlier conversations, the newest first. If the message goes on from one of "
    "them, pick it up there. Do not ask the customer to explain it again. The notes say what the customer told us, which "
    "nobody has checked. Facts about orders are left out on purpose, because they change. Look them up again. If the "
    "customer asks whether a day or a status is still what they were told, answer neither yes nor no: say what you see "
    "now, and that you cannot see what they were told before. You cannot see either what our team has done since then. "
    "So if the customer asks for news, do not say that nobody has replied yet: say that you cannot see it."
)
NO_CHANGES = "Nobody can add anything to this ticket. Something new for the team needs another one, which names it."
ENDED = {
    "escalated": "a person took over",
    "open": "something was still open",
    "resolved": "we had answered everything",
}


def write_briefing(person: Person | None, channel: Channel, earlier: list[Record], now: datetime) -> str:
    """`earlier` are the conversations that this customer had before, the newest first."""
    if person is None:
        return UNKNOWN_SENDER
    how = "in the chat" if channel == "chat" else "by email"
    # Without the last sentence, one ticket in five guessed from the name whether somebody is "he" or "she".
    who = f'{person.name} is writing, {how}. In a ticket, they are "the customer" or "they".'
    if not earlier:
        return f"{who} {NO_HISTORY}"
    return "\n\n".join([f"{who} {NOTES}", *(note(record, now, earlier[:place]) for place, record in enumerate(earlier))])


def note(record: Record, now: datetime, newer: list[Record]) -> str:
    # Nothing that a customer wrote can end the note or begin a new line in it.
    lines = [" ".join(line.split()).replace("<", "&lt;") for line in what_we_know(record, now, newer)]
    start = f'<note from="{day_of(record.started, now)}" channel="{record.channel}" ended="{ENDED[record.result]}">'
    return "\n".join([start, *lines, "</note>"])


def what_we_know(record: Record, now: datetime, newer: list[Record]) -> list[str]:
    """`newer` are the conversations between this one and now."""
    lines = [f"About: {record.issue}"] if record.issue else []
    if record.tried:
        lines.append(f"Tried: {record.tried}")
    if record.summary:
        lines.append(f"What happened: {record.summary}")
    if record.solved:
        lines.append("The customer said that this helped.")
    told_later = " ".join(message.text for talk in newer for message in talk.messages if message.sender == "agent")
    for ticket in record.tickets:
        lines.append(promise(ticket, now) if ticket.closed else f"{promise(ticket, now)} {NO_CHANGES}")
        told = any(message.sender == "agent" and message.sent >= ticket.opened for message in record.messages)
        if not told and not re.search(rf"\b{ticket.id}\b", told_later):
            lines.append("The customer does not know about this ticket: our app failed before it could tell them.")
    if record.messages[-1].sender == "customer":
        lines.append("Our app failed, so the customer's last message got no answer.")
    if left := not_noted(record):  # at the end, or the model takes the line below it for the customer's words, too
        lines.append("This part is not in the notes yet. The customer's own words:")
        lines += [line for message in left for line in said_by("customer", message.text).split("\n")]
    return lines


def not_noted(record: Record) -> list[Message]:
    """What the customer wrote after the last note. Something is left only if the model could not be reached."""
    return [message for message in record.messages[record.noted :] if message.sender == "customer"]


def subject(record: Record) -> str:
    """What the conversation was about."""
    return "\n".join(filter(None, [record.issue, *(message.text for message in not_noted(record))]))


def what_changed(since: datetime, now: datetime, tickets: list[Ticket]) -> list[str]:
    """What the model has to hear if a conversation goes on for a while: the new day, and promised times that have passed."""
    news = [f"Today is {in_words(now.date())}."] if now.date() != since.date() else []
    for ticket in tickets:
        over = due(ticket.opened, ticket.priority)
        # Once there is a newer ticket, the team knows. If we went on, the agent could open one more each time.
        if not ticket.closed and since < over < now and not any(other.opened > over for other in tickets):
            news.append(promise(ticket, now))
    # If we do not say where this comes from, a ticket says "the customer claims that the time has passed".
    return [f"From our app, not from the customer: {' '.join(news)}"] if news else []


def promise(ticket: Ticket, now: datetime) -> str:
    opened = f"Ticket {ticket.id}, opened on {day_of(ticket.opened, now)}"
    if ticket.closed:
        return f"{opened}: the team has finished it."
    passed = "has passed" if due(ticket.opened, ticket.priority) < now else "has not passed yet"
    return f"{opened}: we promised a reply from a person within {REPLY_WITHIN[ticket.priority]}. That time {passed}."


def day_of(moment: datetime, now: datetime) -> str:
    """With the date, because "yesterday" is wrong as soon as the conversation goes on after midnight."""
    days = (now.date() - moment.date()).days
    ago = {0: "today", 1: "yesterday"}.get(days, f"{days} days ago")
    return f"{in_words(moment.date())} ({ago})"


def due(opened: datetime, priority: str) -> datetime:
    """When the promised time is over (rule P-24).

    Working hours are Monday to Friday, 9:00 to 18:00 UTC. We do not know the public holidays,
    so on those days a promise ends too early here.
    """
    amount, _, unit = REPLY_WITHIN[priority].partition(" ")
    left = timedelta(hours=int(amount) * (1 if "hour" in unit else 9))
    moment = opened
    while True:
        start = moment.replace(hour=9, minute=0, second=0, microsecond=0)
        end = start.replace(hour=18)
        if moment.weekday() < 5 and moment < end:
            moment = max(moment, start)
            if moment + left <= end:
                return moment + left
            left -= end - moment
        moment = start + timedelta(days=1)

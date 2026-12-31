"""What the agent gets to read before a customer's first message: who is writing, and what happened before."""

from datetime import datetime, timedelta

from supportorbit.memory import Channel, Person, Record, Ticket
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
    "now, and that you cannot see what they were told before."
)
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
    return "\n\n".join([f"{who} {NOTES}", *(note(record, now) for record in earlier)])


def note(record: Record, now: datetime) -> str:
    # Without a real "<" and without new lines, no customer can write something that looks like a part of our notes.
    lines = [" ".join(line.split()).replace("<", "&lt;") for line in what_we_know(record, now)]
    start = f'<note from="{ago(record.started, now)}" channel="{record.channel}" ended="{ENDED[record.result]}">'
    return "\n".join([start, *lines, "</note>"])


def what_we_know(record: Record, now: datetime) -> list[str]:
    lines = [f"Wants: {subject(record)}"]
    if record.tried:
        lines.append(f"Tried: {record.tried}")
    if record.summary:
        lines.append(f"What happened: {record.summary}")
    if record.solved:
        lines.append("The customer said that this helped.")
    return lines + [promise(ticket, now) for ticket in record.tickets]


def subject(record: Record) -> str:
    """What the conversation was about. If there is no note, because the model failed, the first message has to do."""
    return record.issue or record.messages[0].text


def promise(ticket: Ticket, now: datetime) -> str:
    opened = f"Ticket {ticket.id}, opened {ago(ticket.opened, now)}"
    if ticket.closed and ticket.closed <= now:
        return f"{opened}: the team has finished it."
    passed = "has passed" if due(ticket.opened, ticket.priority) < now else "has not passed yet"
    return f"{opened}: we promised a reply from a person within {REPLY_WITHIN[ticket.priority]}. That time {passed}."


def ago(moment: datetime, now: datetime) -> str:
    days = (now.date() - moment.date()).days
    return {0: "today", 1: "yesterday"}.get(days, f"{days} days ago")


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

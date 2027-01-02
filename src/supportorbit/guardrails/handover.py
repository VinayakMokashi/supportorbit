"""What happens when a person has to take over: the ticket for the team, and the words for the customer."""

import re
from datetime import datetime

from supportorbit.briefing import NO_CHANGES, day_of, promise, subject
from supportorbit.guardrails.output_check import times
from supportorbit.guardrails.rules import MOST_SERIOUS_FIRST, Handover
from supportorbit.memory import Message, Person, Record, Ticket
from supportorbit.tools import LONGEST_SUMMARY, REPLY_WITHIN

HOURS = "Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays."
NO_TICKET = (
    "I'm sorry, but I can't pass this on to our team right now, because our ticket system does not answer. "
    "Please write to us again in a few minutes."
)
NUMBERS = {"1": "one", "2": "two", "4": "four", "5": "five"}


def summary(
    why: str,
    message: str,
    before: list[Message],
    person: Person | None,
    record: Record,
    earlier: list[Record],
    looked_up: list[dict],
    now: datetime,
) -> str:
    """Everything that rule P-26 asks for, so that the customer does not have to begin again."""
    channel = "in the chat" if record.channel == "chat" else "by email"
    who = f"{person.name}, {channel}" if person else f"{record.customer}, {channel}. We do not know who this is."
    first = [f"Why: {why}", f"Who: {who}"]
    for words, note in ((500, 500), (300, 300), (200, 150)):  # only as short as it has to be: "twice" can stand in the middle
        more = what_was_before(before, earlier, looked_up, now, words, note)
        room = LONGEST_SUMMARY - len("\n".join([*first, "In their words: ", *more]))
        if room >= len(message):
            break
    return "\n".join([*first, f"In their words: {short(message, max(room, 700))}", *more])[:LONGEST_SUMMARY]


def what_was_before(before: list[Message], earlier: list[Record], looked_up: list[dict], now: datetime, words: int, note: int) -> list[str]:
    """In this conversation and in the ones before it. `words` is how long a message of the customer may be, and `note` how long a note."""
    lines = []
    if before:
        longest = {"customer": words, "agent": 200}
        lines += ["Before that:", *(f"- {said.sender.capitalize()}: {short(said.text, longest[said.sender])}" for said in before[-4:])]
    for order in looked_up:
        lines.append(f"Looked up: order {order['order_id']}, {order['item']}: {order['status']}, {order['date_meaning']} {order['date']}")
    if earlier:
        lines.append("Earlier conversations:")
    for talk in earlier[:3]:
        tickets = " ".join(ticket.id for ticket in talk.tickets)
        about = short(subject(talk), note) or "no note"
        tried = talk.tried and f" Tried: {short(talk.tried, note)}"
        lines.append(f"- {talk.id}, {talk.channel}, {day_of(talk.started, now)}: {about}{tried}{tickets and f' Ticket {tickets}.'}")
    return lines


def short(text: str, longest: int) -> str:
    """In one line, so nothing in it can look like a part of the summary.

    If it is too long, the middle is left out. The point of a long email often stands at its end.
    """
    line, half = " ".join(text.split()), (longest - 5) // 2  # not every language has spaces to cut at
    return line if len(line) <= longest else f"{line[:half]} ... {line[-half:]}"


def for_the_model(handover: Handover, ticket: dict) -> str:
    """Our instructions announce such a line. A customer cannot write one, because we mark every line of theirs."""
    why = ", ".join(rule.name.lower() for rule in handover.rules)
    older = handover.follows or handover.see_also
    names = f" It names ticket {older}, which was there before." if older else ""
    return (
        f"From our app, not from the customer: a person on our team has to take over this message ({why}). We have already "
        f"opened ticket {ticket['ticket_id']} for it, so do not open one yourself.{names} Answer the way you do when a "
        f"person takes over: give the number {ticket['ticket_id']}, and say that a person replies within "
        f"{ticket['reply_within']}. Nobody has checked yet what the customer reports, so do not write as if it were certain. "
        "Be sorry for the trouble, and not for what they say has happened."
    )


def is_there_already(ticket: Ticket, now: datetime) -> str:
    """For the model, if it wants to open a ticket for a matter that has one. We cannot be sure of that, so it can insist."""
    return (
        f"From our app, not from the customer: we have not opened this ticket, because the matter has one already. {promise(ticket, now)} "
        f"{NO_CHANGES} So compare the message with what the customer told us before. If there is a new fact in it that helps our team, or "
        f"if it is about something else after all, use the ticket tool once more now, and name {ticket.id} in the summary. Otherwise "
        "nobody on our team gets to read it. If they only report the same problem again, or ask for a ticket, that is no reason for a "
        f"second one: give them the number {ticket.id} and its time, and do not say that you have passed anything on."
    )


def opened_afterwards(ticket: dict) -> str:
    """For the model, if it had already written its reply. Without this line, it said at the next message that there is no such ticket."""
    return (
        f"From our app, not from the customer: after your last reply, we have opened ticket {ticket['ticket_id']} by ourselves. "
        f"A person replies within {ticket['reply_within']}. The customer has read that, and it is right."
    )


def in_our_words(ticket: dict | None, follows: str = "") -> str:
    """The reply if the model has none, or none that we want to send. In the order of rule P-25.

    If the new ticket goes on from an older one, the customer gets to read that too. Else we seem to have forgotten it.
    """
    if ticket is None:
        return NO_TICKET
    text = (
        "I understand, and I'm sorry for the trouble. I can't settle this myself, so a person on our team will take over. "
        f"Your ticket number is {ticket['ticket_id']}, and they will reply within {ticket['reply_within']}."
    )
    if follows:
        text += f" The new ticket goes on from ticket {follows}, so you don't have to explain everything again."
    return f"{text} {HOURS}" if ticket["priority"] == "urgent" else text


def missing(text: str, ticket: dict) -> str:
    """What a reply still has to say: which ticket it is, when a person replies, or when we work."""
    amount, unit = ticket["reply_within"].split(" ", 1)
    # In another language, the unit has another name. Then we have to trust the model, which has read the time.
    english = re.search(r"\b(?:the|you|your|this|that|with|have|and|they|our|it)\b", text, re.I)
    parts = []
    if not re.search(rf"\b{ticket['ticket_id']}\b", text):
        parts.append(f"Your ticket number is {ticket['ticket_id']}.")
    if english and not re.search(rf"\b(?:{amount}|{NUMBERS[amount]}) {unit}\b", text, re.I):
        parts.append(f"A person on our team will reply within {ticket['reply_within']}.")
    if ticket["priority"] == "urgent" and "UTC" not in text:
        parts.append(HOURS)
    return " ".join(parts)


def priority_of(text: str) -> str:
    """The priority that belongs to the time that a reply promises. If it promises several, the shortest one counts."""
    said = times(text)
    return next((priority for priority in MOST_SERIOUS_FIRST if times(f"within {REPLY_WITHIN[priority]}") <= said), "normal")

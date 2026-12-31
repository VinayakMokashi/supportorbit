"""The made-up past. With it, the agent knows our made-up customers as if it had talked to them before."""

from datetime import UTC, datetime, time, timedelta

from supportorbit.memory import Message, Record, Ticket
from supportorbit.synthetic import Company, Conversation
from supportorbit.synthetic import Ticket as MadeUpTicket


def made_up_past(company: Company) -> list[Record]:
    """Without Tom's email of today, which has no note: our agent still has to answer that one."""
    tickets = {ticket.id: ticket for ticket in company.tickets}
    return [as_record(talk, [tickets[id] for id in talk.tickets]) for talk in company.conversations if talk.note]


def as_record(talk: Conversation, tickets: list[MadeUpTicket]) -> Record:
    # The data only says when a conversation began, and on which day a ticket was closed.
    sent = [talk.started + timedelta(minutes=number) for number in range(len(talk.messages))]
    return Record(
        id=talk.id,
        customer=talk.customer,
        channel=talk.channel,
        source="history",
        started=talk.started,
        messages=[Message(message.sender, message.text, when) for message, when in zip(talk.messages, sent, strict=True)],
        tickets=[
            Ticket(ticket.id, ticket.priority, sent[-1], ticket.closed and datetime.combine(ticket.closed, time(17), UTC))
            for ticket in tickets
        ],
        issue=talk.note.issue,
        tried=talk.note.tried,
        summary=talk.note.summary,
        escalated=talk.result == "escalated",
        solved=talk.note.solved,
        noted=len(talk.messages),
    )

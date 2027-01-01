"""The made-up company data, with real dates.

The files in data/synthetic count days from today: 0 is today, -1 was yesterday, 3 is three
days from now. That way Tom's chat is always "yesterday", whenever you run the project.
"""

import json
from calendar import monthrange
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal

from supportorbit.config import ROOT

FOLDER = ROOT / "data" / "synthetic"

OrderStatus = Literal["active", "payment failed", "cancelled", "preparing", "shipped", "delivered", "returned"]


@dataclass(frozen=True)
class Customer:
    id: str
    name: str
    trade: str
    login: str  # how we know someone in chat
    email: str  # how we know someone in email
    joined: date


@dataclass(frozen=True)
class Order:
    id: str
    customer: str
    item: str
    price_usd: int
    status: OrderStatus
    placed: date
    charged: date  # the latest payment
    date_type: Literal["renewal", "end", "delivery"]
    date: date


@dataclass(frozen=True)
class Ticket:
    id: str
    customer: str
    priority: Literal["low", "normal", "high", "urgent"]
    status: Literal["open", "closed"]
    opened: date
    closed: date | None
    summary: str
    outcome: str | None
    conversation: str | None


@dataclass(frozen=True)
class Message:
    sender: Literal["customer", "agent"]
    text: str


@dataclass(frozen=True)
class Note:
    """What our agent would have written down after a conversation."""

    issue: str
    tried: str
    summary: str
    solved: bool


@dataclass(frozen=True)
class Conversation:
    id: str
    customer: str
    channel: Literal["chat", "email"]
    started: datetime
    messages: tuple[Message, ...]
    result: Literal["resolved", "open", "escalated"] | None  # None: not history, our agent has to answer it
    tickets: tuple[str, ...]
    continues: str | None  # an earlier conversation about the same thing
    note: Note | None  # only the one without a result has none


@dataclass(frozen=True)
class Company:
    customers: list[Customer]
    orders: list[Order]
    tickets: list[Ticket]
    conversations: list[Conversation]


def add_months(day: date, months: int) -> date:
    """The same day of the month, or the last day if that month is shorter."""
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))


def load(today: date) -> Company:
    def rows(name: str) -> list[dict]:
        return json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))

    def day(number: int | None) -> date | None:
        return None if number is None else today + timedelta(days=number)

    def customer(row: dict) -> Customer:
        return Customer(joined=day(row.pop("joined_day")), **row)

    def order(row: dict) -> Order:
        charged = day(row.pop("charged_day"))
        if "period" in row:  # a plan: every payment is on the same day of the month
            months = {"month": 1, "year": 12}[row.pop("period")]
            placed = add_months(charged, -months * row.pop("renewals"))
            date_type = "end" if row["status"] == "cancelled" else "renewal"
            return Order(placed=placed, charged=charged, date_type=date_type, date=add_months(charged, months), **row)
        return Order(placed=charged, charged=charged, date_type="delivery", date=day(row.pop("delivery_day")), **row)

    def ticket(row: dict) -> Ticket:
        return Ticket(opened=day(row.pop("opened_day")), closed=day(row.pop("closed_day")), **row)

    def conversation(row: dict) -> Conversation:
        started = datetime.combine(day(row.pop("day")), time.fromisoformat(row.pop("time")), UTC)
        messages = tuple(Message(message["from"], message["text"]) for message in row.pop("messages"))
        note = row.pop("note")
        return Conversation(
            started=started, messages=messages, tickets=tuple(row.pop("tickets")), note=note and Note(**note), **row
        )

    return Company(
        customers=[customer(row) for row in rows("customers")],
        orders=[order(row) for row in rows("orders")],
        tickets=[ticket(row) for row in rows("tickets")],
        conversations=[conversation(row) for row in rows("conversations")],
    )

"""What the agent remembers: who is who, and what was said in every conversation.

docs/memory.md explains what is kept, what is left out, and why. Every function that reads a
conversation needs a customer id, so nobody can get to see the conversation of somebody else.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from supportorbit.config import MEMORY
from supportorbit.synthetic import Customer

Channel = Literal["chat", "email"]
Source = Literal["live", "test", "replay"]
Result = Literal["escalated", "open", "resolved"]

TABLES = """
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS identities (  -- every name under which we know a customer
    channel TEXT NOT NULL CHECK (channel IN ('chat', 'email')),
    address TEXT NOT NULL,  -- the login in chat, or the email address, in small letters
    customer TEXT NOT NULL REFERENCES customers (id),
    PRIMARY KEY (channel, address)
) STRICT;

CREATE TABLE IF NOT EXISTS conversations (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Without a proper id, the conversations of several people could end up as one history.
    customer TEXT NOT NULL CHECK (customer GLOB 'C-[0-9][0-9][0-9]' OR customer GLOB 'unverified: *[^ ]*'),
    channel TEXT NOT NULL CHECK (channel IN ('chat', 'email')),
    source TEXT NOT NULL CHECK (source IN ('live', 'test', 'replay')),
    started TEXT NOT NULL,
    ended TEXT,
    result TEXT CHECK (result IN ('escalated', 'open', 'resolved')),
    escalated INTEGER NOT NULL DEFAULT 0,
    unanswered INTEGER NOT NULL DEFAULT 0,
    solved INTEGER NOT NULL DEFAULT 0,
    issue TEXT NOT NULL DEFAULT '',
    tried TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT ''
) STRICT;
CREATE INDEX IF NOT EXISTS conversations_of_a_customer ON conversations (customer, started);

CREATE TABLE IF NOT EXISTS messages (
    conversation INTEGER NOT NULL REFERENCES conversations (number) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    sender TEXT NOT NULL CHECK (sender IN ('customer', 'agent')),
    text TEXT NOT NULL,
    sent TEXT NOT NULL,
    PRIMARY KEY (conversation, position)
) STRICT;

CREATE TABLE IF NOT EXISTS tickets (  -- those that the agent opened
    id TEXT NOT NULL,
    conversation INTEGER NOT NULL REFERENCES conversations (number) ON DELETE CASCADE,
    priority TEXT NOT NULL,
    opened TEXT NOT NULL,
    closed TEXT,
    reason TEXT NOT NULL DEFAULT '',  -- why a person took over; empty if the agent stayed in charge
    follows TEXT NOT NULL DEFAULT '',  -- the ticket that was there before for the same matter
    PRIMARY KEY (conversation, id)
) STRICT;
"""

# How a conversation ended: the first line that fits (rule P-33 of the support policy).
RESULT = """CASE
    WHEN escalated THEN 'escalated'
    WHEN unanswered OR number IN (SELECT conversation FROM tickets) THEN 'open'
    ELSE 'resolved'
END"""
SILENCE = timedelta(hours=24)  # after this time without a message, a conversation is over


@dataclass(frozen=True)
class Person:
    id: str
    name: str


@dataclass(frozen=True)
class Message:
    sender: Literal["customer", "agent"]
    text: str
    sent: datetime


@dataclass(frozen=True)
class Ticket:
    id: str
    priority: str
    opened: datetime
    closed: datetime | None = None  # when the team was done with it
    reason: str = ""  # why a person took over. Empty if the agent stayed in charge
    follows: str = ""  # the ticket that was there before for the same matter


@dataclass
class Record:
    """One conversation, as the memory keeps it."""

    id: str
    customer: str
    channel: Channel
    source: Source
    started: datetime
    messages: list[Message] = field(default_factory=list)
    tickets: list[Ticket] = field(default_factory=list)
    # The case note: what somebody needs to know to go on from here. Never the status of an order,
    # a date or an amount. Those change, so they have to be looked up again.
    issue: str = ""
    tried: str = ""
    summary: str = ""
    escalated: bool = False  # a person has taken over, at any point
    unanswered: bool = False  # a question was left without an answer
    solved: bool = False  # the customer said that the answer helped
    # Only the memory itself fills in these two, when the conversation is over.
    ended: datetime | None = None
    result: Result | None = None


class Memory:
    def __init__(self, file: Path = MEMORY):
        self._file = file
        file.parent.mkdir(parents=True, exist_ok=True)
        with self._open() as db:
            db.executescript(TABLES)

    @contextmanager
    def _open(self) -> Iterator[sqlite3.Connection]:
        """Everything that happens inside the `with` block is saved together, or not at all."""
        with closing(sqlite3.connect(self._file)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            yield db

    def add_customer(self, customer: Customer) -> None:
        """Also for somebody we know already. Then an address that they no longer have stops counting."""
        with self._open() as db:
            db.execute("INSERT INTO customers VALUES (?, ?) ON CONFLICT DO UPDATE SET name = excluded.name", (customer.id, customer.name))
            db.execute("DELETE FROM identities WHERE customer = ?", (customer.id,))
            for channel, address in (("chat", customer.login), ("email", customer.email)):
                db.execute("INSERT INTO identities VALUES (?, ?, ?)", (channel, address.lower(), customer.id))

    def who_is(self, channel: Channel, address: str) -> Person | None:
        """None if we do not know the address."""
        with self._open() as db:
            row = db.execute(
                "SELECT id, name FROM customers JOIN identities ON customer = id WHERE channel = ? AND address = ?",
                (channel, address.strip().lower()),
            ).fetchone()
        return Person(**row) if row else None

    def start(self, customer: str, channel: Channel, source: Source, now: datetime) -> Record:
        """A new conversation with a number of its own. It ends the ones that the customer had before."""
        with self._open() as db:
            self._end(db, now, "customer = ?", customer)
            number = db.execute(
                "INSERT INTO conversations (customer, channel, source, started) VALUES (?, ?, ?, ?)",
                (customer, channel, source, in_utc(now)),
            ).lastrowid
        return Record(name_of(number), customer, channel, source, now)

    def save(self, record: Record) -> None:
        """Everything about this conversation, as it is now. A message or a ticket that was saved before never gets lost."""
        number = number_of(record)
        with self._open() as db:
            changed = db.execute(
                "UPDATE conversations SET escalated = ?, unanswered = ?, solved = ?, issue = ?, tried = ?, summary = ?"
                " WHERE number = ? AND customer = ?",
                (
                    record.escalated,
                    record.unanswered,
                    record.solved,
                    record.issue,
                    record.tried,
                    record.summary,
                    number,
                    record.customer,
                ),
            ).rowcount
            if not changed:
                raise LookupError(f"{record.customer} has no conversation {record.id}.")
            db.executemany(
                "REPLACE INTO messages VALUES (?, ?, ?, ?, ?)",
                [(number, n, message.sender, message.text, in_utc(message.sent)) for n, message in enumerate(record.messages)],
            )
            db.executemany(
                "REPLACE INTO tickets VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        ticket.id,
                        number,
                        ticket.priority,
                        in_utc(ticket.opened),
                        ticket.closed and in_utc(ticket.closed),
                        ticket.reason,
                        ticket.follows,
                    )
                    for ticket in record.tickets
                ],
            )
            # The last note is written after the last reply. By then, the conversation may be over.
            db.execute(f"UPDATE conversations SET result = {RESULT} WHERE number = ? AND ended IS NOT NULL", (number,))

    def end(self, record: Record, now: datetime) -> None:
        with self._open() as db:
            self._end(db, now, "number = ? AND customer = ?", number_of(record), record.customer)

    def end_silent(self, now: datetime) -> None:
        """Ends every conversation in which nobody has written for a day."""
        with self._open() as db:
            last = "coalesce((SELECT max(sent) FROM messages WHERE conversation = number), started)"
            self._end(db, now, f"{last} <= ?", in_utc(now - SILENCE))

    def _end(self, db: sqlite3.Connection, now: datetime, which: str, *values: str | int) -> None:
        db.execute(
            f"UPDATE conversations SET ended = ?, result = {RESULT} WHERE ended IS NULL AND {which}", (in_utc(now), *values)
        )

    def has_ended(self, record: Record) -> bool:
        with self._open() as db:
            query = "SELECT 1 FROM conversations WHERE number = ? AND customer = ? AND ended IS NULL"
            return db.execute(query, (number_of(record), record.customer)).fetchone() is None

    def conversations(self, customer: str, newest: int = 5) -> list[Record]:
        """The latest conversations of one customer, the newest first."""
        with self._open() as db:
            rows = db.execute(
                "SELECT * FROM conversations WHERE customer = ? ORDER BY started DESC, number DESC LIMIT ?", (customer, newest)
            ).fetchall()
            return [self._read(db, row) for row in rows]

    def _read(self, db: sqlite3.Connection, row: sqlite3.Row) -> Record:
        messages = db.execute("SELECT * FROM messages WHERE conversation = ? ORDER BY position", (row["number"],))
        tickets = db.execute("SELECT * FROM tickets WHERE conversation = ? ORDER BY opened, id", (row["number"],))
        return Record(
            id=name_of(row["number"]),
            customer=row["customer"],
            channel=row["channel"],
            source=row["source"],
            started=datetime.fromisoformat(row["started"]),
            messages=[Message(m["sender"], m["text"], datetime.fromisoformat(m["sent"])) for m in messages],
            tickets=[
                Ticket(t["id"], t["priority"], datetime.fromisoformat(t["opened"]), moment(t["closed"]), t["reason"], t["follows"])
                for t in tickets
            ],
            issue=row["issue"],
            tried=row["tried"],
            summary=row["summary"],
            escalated=bool(row["escalated"]),
            unanswered=bool(row["unanswered"]),
            solved=bool(row["solved"]),
            ended=moment(row["ended"]),
            result=row["result"],
        )


def name_of(number: int) -> str:
    return f"V-{number:02d}"


def number_of(record: Record) -> int:
    return int(record.id.removeprefix("V-"))


def in_utc(moment: datetime) -> str:
    """The database compares times as text. That only works if all of them are in the same time zone."""
    return moment.astimezone(UTC).isoformat()


def moment(text: str | None) -> datetime | None:
    return datetime.fromisoformat(text) if text else None

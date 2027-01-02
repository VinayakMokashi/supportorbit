"""What the agent remembers: who is who, and what was said in every conversation.

docs/memory.md explains what is kept, what is left out, and why. Every function that reads what was
said needs a customer id, so nobody can get to see the conversation of somebody else. `outcomes` looks at
the conversations of everybody, but it only says how they went.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock
from typing import Literal

from supportorbit.config import MEMORY
from supportorbit.synthetic import Customer
from supportorbit.tools import savable

Channel = Literal["chat", "email"]
Source = Literal["live", "test", "replay", "history"]
Result = Literal["escalated", "open", "resolved"]

VERSION = 2  # Raise it when you change the tables. A file with other tables is refused then
TABLES = """
CREATE TABLE customers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL
) STRICT;

CREATE TABLE identities (  -- every name under which we know a customer
    channel TEXT NOT NULL CHECK (channel IN ('chat', 'email')),
    address TEXT NOT NULL COLLATE NOCASE,  -- the login in chat, or the email address. "TOM" is the same as "tom"
    customer TEXT NOT NULL REFERENCES customers (id),
    PRIMARY KEY (channel, address)
) STRICT;

CREATE TABLE conversations (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Without a proper id, the conversations of several people could end up as one history.
    customer TEXT NOT NULL CHECK (customer GLOB 'C-[0-9][0-9][0-9]' OR customer GLOB 'unverified: *[^ ]@[^ ]*'),
    channel TEXT NOT NULL CHECK (channel IN ('chat', 'email')),
    source TEXT NOT NULL CHECK (source IN ('live', 'test', 'replay', 'history')),
    started TEXT NOT NULL,
    ended TEXT,
    result TEXT CHECK (result IN ('escalated', 'open', 'resolved')),
    escalated INTEGER NOT NULL DEFAULT 0,
    unanswered INTEGER NOT NULL DEFAULT 0,
    solved INTEGER NOT NULL DEFAULT 0,
    issue TEXT NOT NULL DEFAULT '',
    tried TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    noted INTEGER NOT NULL DEFAULT 0,  -- how many of the messages the case note covers
    saves INTEGER NOT NULL DEFAULT 0  -- how often it was saved
) STRICT;

CREATE INDEX conversations_of_a_customer ON conversations (customer, started);

CREATE TABLE messages (
    conversation INTEGER NOT NULL REFERENCES conversations (number) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    sender TEXT NOT NULL CHECK (sender IN ('customer', 'agent')),
    text TEXT NOT NULL,
    sent TEXT NOT NULL,
    PRIMARY KEY (conversation, position)
) STRICT;

CREATE TABLE tickets (  -- those that the agent opened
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
    WHEN unanswered THEN 'open'
    WHEN number IN (SELECT conversation FROM tickets) THEN 'open'
    WHEN 'customer' = (SELECT sender FROM messages WHERE conversation = number ORDER BY position DESC LIMIT 1) THEN 'open'
    ELSE 'resolved'
END"""
SILENCE = timedelta(hours=24)  # after this time without a message, a conversation is over


class OutOfDate(Exception):
    """Somebody else has saved this conversation since you read it. Read it again, put your change into the new copy, and save that."""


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
    messages: list[Message]
    tickets: list[Ticket] = field(default_factory=list)
    # The case note: what somebody needs to know to go on from here. Never the status of an order,
    # a date or an amount. Those change, so they have to be looked up again.
    issue: str = ""
    tried: str = ""
    summary: str = ""
    escalated: bool = False  # a person has taken over, at any point. Nobody can take that back
    unanswered: bool = False  # the agent had to leave a question without an answer
    solved: bool = False  # the customer said that the answer helped
    noted: int = 0  # how many of the messages the case note covers. If the model fails, some are left
    # Only the memory itself fills in the rest.
    ended: datetime | None = None
    result: Result | None = None
    saves: int = 0  # how often it was saved. This is how the memory notices an old copy


@dataclass(frozen=True)
class Outcome:
    """How one conversation went, for the support lead. Nothing in here was written by a customer or by the agent."""

    id: str
    name: str  # of the customer. Empty if nobody has checked who was writing
    channel: Channel
    started: datetime
    ended: datetime | None  # None as long as it goes on
    result: Result | None
    answered: datetime | None  # when the agent wrote for the last time
    tickets: list[Ticket]


class Memory:
    def __init__(self, file: Path = MEMORY):
        self._file = file
        self._turn = Lock()  # one thread at a time
        file.parent.mkdir(parents=True, exist_ok=True)
        with self._open() as db:
            [version] = db.execute("PRAGMA user_version").fetchone()
            if version != VERSION:
                if db.execute("SELECT 1 FROM sqlite_master").fetchone():
                    raise RuntimeError(f"{file} comes from another version of this project. Move it away, then start again.")
                for statement in TABLES.split("\n\n"):
                    db.execute(statement)
                db.execute(f"PRAGMA user_version = {VERSION}")

    @contextmanager
    def _open(self, saving: Record | None = None) -> Iterator[sqlite3.Connection]:
        """What happens inside the `with` block is one step. It is saved completely or not at all, and nobody
        else can change anything in between. So a reader never sees half of what somebody saves."""
        with self._turn:
            with closing(sqlite3.connect(self._file)) as db, db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys = ON")
                db.execute("BEGIN IMMEDIATE")
                yield db
            if saving:  # Not earlier: only now is it certain that everything was saved
                saving.saves += 1

    # --- who is who

    def add_customer(self, customer: Customer) -> None:
        """Also for somebody we know already. Then an address that they no longer have stops counting."""
        with self._open() as db:
            db.execute("INSERT INTO customers VALUES (?, ?) ON CONFLICT DO UPDATE SET name = excluded.name", (customer.id, customer.name))
            db.execute("DELETE FROM identities WHERE customer = ?", (customer.id,))
            for channel, address in (("chat", customer.login), ("email", customer.email)):
                db.execute("INSERT INTO identities VALUES (?, ?, ?)", (channel, address, customer.id))

    def who_is(self, channel: Channel, address: str) -> Person | None:
        """None if we do not know the address."""
        with self._open() as db:
            row = db.execute(
                "SELECT id, name FROM customers JOIN identities ON customer = id WHERE channel = ? AND address = ?",
                (channel, savable(address).strip()),
            ).fetchone()
        return Person(**row) if row else None

    # --- writing

    def start(self, customer: str, channel: Channel, source: Source, text: str, now: datetime) -> Record:
        """A new conversation begins with a message from the customer. It ends the one that they had before."""
        record = Record("", savable(customer), channel, source, now, [Message("customer", text, now)])
        with self._open(record) as db:
            self._end_silent(db, now)
            # Only one from the same source. A test must not end the chat that somebody is having right now.
            self._end(db, now, "customer = ? AND source = ?", record.customer, source)
            number = db.execute(
                "INSERT INTO conversations (customer, channel, source, started) VALUES (?, ?, ?, ?)",
                (record.customer, channel, source, in_utc(now)),
            ).lastrowid
            record.id = name_of(number)
            self._save(db, record)
        return record

    def save(self, record: Record) -> None:
        """Everything about this conversation, as it is now."""
        with self._open(record) as db:
            self._save(db, record)

    def end(self, record: Record, now: datetime) -> None:
        """Saves the conversation a last time and ends it."""
        with self._open(record) as db:
            self._end_silent(db, now)
            self._save(db, record)
            self._end(db, now, "number = ?", number_of(record))

    def leave_out(self, record: Record) -> None:
        """What was said so far does not need a note any more. Then the next conversation gets nothing of it word for word.

        This does not count as a save. So whoever has this conversation open right now can still save an answer or a note.
        """
        with self._open() as db:
            count = "SELECT count(*) FROM messages WHERE conversation = number"
            db.execute(f"UPDATE conversations SET noted = ({count}) WHERE number = ? AND customer = ?", (number_of(record), record.customer))

    def set_history(self, past: list[Record], last_number: int) -> None:
        """Puts the made-up past in place of the one that was there before, because its days move along with today.

        Everything else stays as it is. New conversations get numbers after `last_number`.
        """
        with self._open() as db:
            db.execute("DELETE FROM conversations WHERE source = 'history'")
            for record in past:
                db.execute(
                    "INSERT INTO conversations (number, customer, channel, source, started) VALUES (?, ?, ?, 'history', ?)",
                    (number_of(record), record.customer, record.channel, in_utc(record.started)),
                )
                self._save(db, record)
                self._end(db, record.messages[-1].sent, "number = ?", number_of(record))
            # SQLite begins to count with the first conversation. Without any, there is no line to change yet.
            db.execute("INSERT INTO sqlite_sequence SELECT 'conversations', 0 WHERE NOT EXISTS (SELECT * FROM sqlite_sequence WHERE name = 'conversations')")
            db.execute("UPDATE sqlite_sequence SET seq = max(seq, ?) WHERE name = 'conversations'", (last_number,))

    def end_silent(self, now: datetime) -> None:
        """Ends every conversation in which nobody has written for a day."""
        with self._open() as db:
            self._end_silent(db, now)

    def _save(self, db: sqlite3.Connection, record: Record) -> None:
        number = number_of(record)
        found = db.execute("SELECT saves FROM conversations WHERE number = ? AND customer = ?", (number, record.customer)).fetchone()
        if not found:
            raise LookupError(f"{record.customer} has no conversation {record.id}.")
        if found["saves"] != record.saves:
            raise OutOfDate(f"Somebody else has saved {record.id} in the meantime.")
        messages = [(message.sender, savable(message.text), in_utc(message.sent)) for message in record.messages]
        stored = [tuple(row) for row in self._messages(db, number)]
        if messages[: len(stored)] != stored:
            raise ValueError(f"Messages can only be added, but {record.id} has lost or changed one.")
        for position, message in enumerate(messages[len(stored) :], len(stored)):
            db.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?)", (number, position, *message))
        for ticket in record.tickets:
            db.execute(
                "REPLACE INTO tickets (conversation, id, priority, opened, closed, reason, follows) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    number,
                    ticket.id,
                    ticket.priority,
                    in_utc(ticket.opened),
                    ticket.closed and in_utc(ticket.closed),
                    savable(ticket.reason),
                    ticket.follows,
                ),
            )
        db.execute(
            "UPDATE conversations SET saves = saves + 1, escalated = max(escalated, ?), unanswered = ?, solved = ?, issue = ?, tried = ?,"
            " summary = ?, noted = max(noted, ?) WHERE number = ?",
            (
                record.escalated,
                record.unanswered,
                record.solved,
                savable(record.issue),
                savable(record.tried),
                savable(record.summary),
                record.noted,
                number,
            ),
        )
        # The last note is written after the last reply. By then, the conversation may be over.
        db.execute(f"UPDATE conversations SET result = {RESULT} WHERE number = ? AND ended IS NOT NULL", (number,))

    def _end(self, db: sqlite3.Connection, when: datetime, which: str, *values: str | int) -> None:
        db.execute(
            f"UPDATE conversations SET ended = max(started, ?), result = {RESULT} WHERE ended IS NULL AND {which}", (in_utc(when), *values)
        )

    def _end_silent(self, db: sqlite3.Connection, now: datetime) -> None:
        last_words = db.execute(
            "SELECT number, max(sent) AS sent FROM conversations JOIN messages ON conversation = number WHERE ended IS NULL GROUP BY number"
        ).fetchall()
        for number, sent in last_words:
            over = datetime.fromisoformat(sent) + SILENCE  # it ended then, no matter when we notice
            if over <= now:
                self._end(db, over, "number = ?", number)

    # --- reading

    def has_ended(self, record: Record, now: datetime) -> bool:
        """Ask this before you add a message from the customer. If it is over, start a new conversation."""
        with self._open() as db:
            self._end_silent(db, now)
            query = "SELECT 1 FROM conversations WHERE number = ? AND customer = ? AND ended IS NULL"
            return db.execute(query, (number_of(record), record.customer)).fetchone() is None

    def conversations(self, customer: str, source: Source, newest: int = 5) -> list[Record]:
        """The latest conversations of one customer, the newest first: those from this source, and the made-up past."""
        with self._open() as db:
            rows = db.execute(
                "SELECT * FROM conversations WHERE customer = ? AND source IN (?, 'history') ORDER BY started DESC, number DESC LIMIT ?",
                (savable(customer), source, newest),
            ).fetchall()
            return [self._read(db, row) for row in rows]

    def outcomes(self, source: Source, now: datetime) -> list[Outcome]:
        """How every conversation from this source went, the oldest first."""
        with self._open() as db:
            self._end_silent(db, now)
            rows = db.execute(
                "SELECT conversations.*, name, (SELECT max(sent) FROM messages WHERE conversation = number AND sender = 'agent') AS answered"
                " FROM conversations LEFT JOIN customers ON id = customer WHERE source = ? ORDER BY number",
                (source,),
            ).fetchall()
            return [
                Outcome(
                    id=name_of(row["number"]),
                    name=row["name"] or "",
                    channel=row["channel"],
                    started=datetime.fromisoformat(row["started"]),
                    ended=moment(row["ended"]),
                    result=row["result"],
                    answered=moment(row["answered"]),
                    tickets=self._tickets(db, row["number"]),
                )
                for row in rows
            ]

    def _read(self, db: sqlite3.Connection, row: sqlite3.Row) -> Record:
        return Record(
            id=name_of(row["number"]),
            customer=row["customer"],
            channel=row["channel"],
            source=row["source"],
            started=datetime.fromisoformat(row["started"]),
            messages=[Message(sender, text, datetime.fromisoformat(sent)) for sender, text, sent in self._messages(db, row["number"])],
            tickets=self._tickets(db, row["number"]),
            issue=row["issue"],
            tried=row["tried"],
            summary=row["summary"],
            escalated=bool(row["escalated"]),
            unanswered=bool(row["unanswered"]),
            solved=bool(row["solved"]),
            noted=row["noted"],
            ended=moment(row["ended"]),
            result=row["result"],
            saves=row["saves"],
        )

    def _messages(self, db: sqlite3.Connection, number: int) -> sqlite3.Cursor:
        return db.execute("SELECT sender, text, sent FROM messages WHERE conversation = ? ORDER BY position", (number,))

    def _tickets(self, db: sqlite3.Connection, number: int) -> list[Ticket]:
        rows = db.execute("SELECT * FROM tickets WHERE conversation = ? ORDER BY opened, id", (number,))
        return [
            Ticket(row["id"], row["priority"], datetime.fromisoformat(row["opened"]), moment(row["closed"]), row["reason"], row["follows"])
            for row in rows
        ]


def name_of(number: int) -> str:
    return f"V-{number:02d}"


def number_of(record: Record) -> int:
    return int(record.id.removeprefix("V-"))


def in_utc(moment: datetime) -> str:
    """The database compares times as text. That only works if all of them are in the same time zone."""
    if moment.tzinfo is None:
        raise ValueError("A time has to say in which time zone it is.")
    return moment.astimezone(UTC).isoformat()


def moment(text: str | None) -> datetime | None:
    return datetime.fromisoformat(text) if text else None

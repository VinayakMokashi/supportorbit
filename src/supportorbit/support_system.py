"""The company's own system: its orders and its tickets, in a SQLite file.

Only the two tools open it. The agent has no other way to get at an order or a ticket.
"""

import sqlite3
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

from supportorbit.config import SUPPORT_SYSTEM
from supportorbit.synthetic import load

TABLES = """
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    customer TEXT NOT NULL,
    item TEXT NOT NULL,
    status TEXT NOT NULL,
    date TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS tickets (
    number INTEGER PRIMARY KEY AUTOINCREMENT,  -- never gives a number twice, even if a ticket is deleted
    customer TEXT NOT NULL,
    priority TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    opened TEXT NOT NULL,
    closed TEXT,
    summary TEXT NOT NULL,
    outcome TEXT,
    conversation TEXT
) STRICT;
"""


WAIT_FOR_OTHERS = 5  # seconds, while another program is writing. Can happen twice in a call, and the app waits for 20


def today() -> date:
    """The company works in UTC, like the times in the memory. The date on this computer can be another one."""
    return datetime.now(UTC).date()


def refresh(today: date, file: Path = SUPPORT_SYSTEM) -> None:
    """Make the file if it is missing, and move the dates of the made-up orders and tickets to `today`.

    The tickets that the agent has opened stay as they are.
    """
    file.parent.mkdir(parents=True, exist_ok=True)
    company = load(today)
    with closing(sqlite3.connect(file)) as db, db:
        # All or nothing, so no lookup ever finds it half done. A script saves its changes by itself,
        # unless it begins a transaction. Then they belong together with everything below.
        db.executescript(f"BEGIN IMMEDIATE;{TABLES}")
        db.execute("DELETE FROM orders")
        db.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
            [(order.id, order.customer, order.item, order.status, order.date.isoformat()) for order in company.orders],
        )
        db.executemany(
            "REPLACE INTO tickets VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    int(ticket.id.removeprefix("T-")),
                    ticket.customer,
                    ticket.priority,
                    ticket.status,
                    ticket.opened.isoformat(),
                    ticket.closed and ticket.closed.isoformat(),
                    ticket.summary,
                    ticket.outcome,
                    ticket.conversation,
                )
                for ticket in company.tickets
            ],
        )


def connect(file: Path) -> sqlite3.Connection:
    """Fails if the file is missing. SQLite would otherwise make a new, empty one."""
    try:
        file.stat()
    except OSError as problem:  # it is missing, or we may not look into the folder
        raise sqlite3.OperationalError(str(problem)) from problem
    db = sqlite3.connect(file, timeout=WAIT_FOR_OTHERS)
    db.row_factory = sqlite3.Row
    return db

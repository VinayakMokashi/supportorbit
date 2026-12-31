"""The company's own system: its orders, in a SQLite file.

Only the order lookup opens it. The agent has no other way to get at an order.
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
"""


def today() -> date:
    """The company works in UTC. The date on this computer can be another one."""
    return datetime.now(UTC).date()


def refresh(today: date, file: Path = SUPPORT_SYSTEM) -> None:
    """Make the file if it is missing, and move the dates of the made-up orders to `today`."""
    file.parent.mkdir(parents=True, exist_ok=True)
    company = load(today)
    with closing(sqlite3.connect(file)) as db, db:  # all or nothing, so no lookup ever finds it half done
        db.executescript(TABLES)
        db.execute("DELETE FROM orders")
        db.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
            [(order.id, order.customer, order.item, order.status, order.date.isoformat()) for order in company.orders],
        )


def connect(file: Path) -> sqlite3.Connection:
    """Fails if the file is missing. SQLite would otherwise make a new, empty one."""
    db = sqlite3.connect(f"{file.absolute().as_uri()}?mode=rw", uri=True)
    db.row_factory = sqlite3.Row
    return db

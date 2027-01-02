"""Keeps what a question has led to, so that nobody has to wait twice for the same thing.

There are two kinds of entries: what our search has found for a question, and the whole answer to a general one.
`agent.py` decides what may get in here. The cache never says who asked, and not even what: of each question, it keeps only
a fingerprint. (The traces do say it, and they are in the same file.)
"""

import hashlib
import json
import logging
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any, Literal

from supportorbit.config import APP_DB

log = logging.getLogger(__name__)

Kind = Literal["search", "answer"]
TABLE = """
CREATE TABLE IF NOT EXISTS cache (
    kind TEXT NOT NULL,
    question TEXT NOT NULL,  -- only its fingerprint
    made_with TEXT NOT NULL,  -- the day, the articles, the instructions and our code. If one of them is another one now, the entry does not count
    value TEXT NOT NULL,  -- as JSON
    PRIMARY KEY (kind, question)
) STRICT
"""


class Cache:
    """If the file cannot be used, nothing is found in it, and the agent goes on without it."""

    def __init__(self, file: Path = APP_DB):
        self._file = file
        file.parent.mkdir(parents=True, exist_ok=True)

    def get(self, made_with: str, kind: Kind, *question: str | int) -> Any | None:
        """What was kept for this question, or None."""
        query = "SELECT value FROM cache WHERE made_with = ? AND kind = ? AND question = ?"
        row = self._run((query, made_with, kind, fingerprint(*question)))
        return json.loads(row[0]) if row else None

    def put(self, made_with: str, kind: Kind, *question: str | int, value: Any) -> None:
        """Whatever was made on another day, or with other articles, instructions or code, goes at the same time."""
        self._run(
            ("DELETE FROM cache WHERE made_with != ?", made_with),
            ("REPLACE INTO cache VALUES (?, ?, ?, ?)", kind, fingerprint(*question), made_with, json.dumps(value)),
        )

    def forget(self, kind: Kind, *question: str | int) -> None:
        self._run(("DELETE FROM cache WHERE kind = ? AND question = ?", kind, fingerprint(*question)))

    def _run(self, *steps: tuple[str, ...]) -> tuple | None:
        """All steps or none of them. Returns the first row that the last one finds."""
        row = None
        try:
            with closing(sqlite3.connect(self._file)) as db, db:
                db.execute(TABLE)
                for statement, *values in steps:
                    row = db.execute(statement, values).fetchone()
        except sqlite3.Error as problem:  # a broken file must not cost anybody their answer
            log.warning("The cache does not work, so we go on without it. %s", problem)
        return row


def same(question: str) -> str:
    """Two questions count as the same one if only capitals, spaces, empty lines or the signs at the very end are different.

    Everything else has to agree. Inside a message, a question mark or a new line changes what the search finds, because it
    cuts the message there.
    """
    lines = (" ".join(line.split()) for line in question.lower().split("\n"))
    return "\n".join(filter(None, lines)).rstrip(" ?!.")


def fingerprint(*parts: str | int) -> str:
    """Short, always the same for the same parts, and it does not tell what they were."""
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()

"""The trace of a conversation: everything that happens in it, step by step, under one id.

Each event is saved as soon as it has happened. So it is there even if the next step fails. The note on Step 24
(docs/steps/24-tracing.md) says what is in a trace, what is left out, and why. The agent never reads one, and no
customer gets to see one: it is for us, when we want to know how an answer came about. The support lead gets to see
what they add up to (`tallies`).
"""

import json
import logging
import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from supportorbit.memory import in_utc

log = logging.getLogger(__name__)

Kind = Literal[
    "message in", "guardrail decision", "cache lookup", "KB search", "model call", "tool call", "escalation", "message out"
]
WAIT = 0.5  # seconds, if another program has locked the file. After that, the event is lost, because the customer is waiting, too
TABLE = """
CREATE TABLE IF NOT EXISTS events (
    number INTEGER PRIMARY KEY,  -- the order in which they happened
    trace TEXT NOT NULL,
    time TEXT NOT NULL,
    kind TEXT NOT NULL,
    data TEXT NOT NULL  -- as JSON
) STRICT
"""
TALLIES = """
SELECT trace, min(time),
    count(*) FILTER (WHERE kind = 'tool call' AND data ->> 'status' = 'ok'),
    count(*) FILTER (WHERE kind = 'tool call' AND data ->> 'status' = 'failed'),
    count(*) FILTER (WHERE kind = 'cache lookup' AND data ->> 'cache' = 'answer' AND data ->> 'result' = 'hit'),
    count(*) FILTER (WHERE kind = 'cache lookup' AND data ->> 'cache' = 'answer' AND data ->> 'result' = 'miss'),
    total(data ->> 'cost_usd') FILTER (WHERE kind = 'model call')
FROM events GROUP BY trace ORDER BY min(number)
"""


@dataclass(frozen=True)
class Tally:
    """What one trace adds up to."""

    conversation: str  # its number, such as "V-12"
    began: datetime
    worked: int  # tool calls. One that did not run, because there was a ticket already, is neither of the two
    failed: int
    hits: int  # general questions whose answer our app had kept
    misses: int
    cost: float  # of all calls of the model, in US dollars


class Traces:
    """The traces of all conversations, in one file."""

    def __init__(self, file: Path):
        self._file = file
        file.parent.mkdir(parents=True, exist_ok=True)

    def begin(self, conversation: str, clock: Callable[[], datetime]) -> "Trace":
        """`conversation` is its number, such as "V-12". If somebody begins with an empty memory, the same numbers
        come again, so the id needs something more."""
        return Trace(f"{conversation}-{uuid4().hex[:8]}", self, clock)

    def find(self, name: str) -> list[str]:
        """The ids that fit, the oldest first. `name` is the number of a conversation, or a whole id, in capitals or not."""
        ids = [id for (id,) in self.run("SELECT trace FROM events GROUP BY trace ORDER BY min(number)")]
        return [id for id in ids if name.upper() in (id.upper(), number_in(id))]

    def export(self, id: str) -> dict:
        """The whole conversation, in the order in which things happened."""
        rows = self.run("SELECT time, kind, data FROM events WHERE trace = ? ORDER BY number", id)
        return {"trace": id, "events": [{"time": time, "kind": kind, **json.loads(data)} for time, kind, data in rows]}

    def tallies(self) -> list[Tally]:
        """All conversations in numbers, the oldest first."""
        return [Tally(number_in(id), datetime.fromisoformat(began), *counted) for id, began, *counted in self.run(TALLIES)]

    def run(self, statement: str, *values: str) -> list[tuple]:
        with closing(sqlite3.connect(self._file, timeout=WAIT)) as db, db:
            db.execute(TABLE)
            return db.execute(statement, values).fetchall()


@dataclass(frozen=True)
class Trace:
    """Of one conversation. Everything that is added here gets the same id."""

    id: str
    traces: Traces
    clock: Callable[[], datetime]

    def add(self, kind: Kind, **data: Any) -> None:
        """Call it as soon as something has happened, and not before."""
        try:
            self.traces.run(
                "INSERT INTO events (trace, time, kind, data) VALUES (?, ?, ?, ?)",
                self.id,
                in_utc(self.clock()),
                kind,
                json.dumps(data),
            )
        except sqlite3.Error as problem:  # a broken file must not cost anybody their answer
            log.error("%s: this event is missing in the trace: %s. %s", self.id, kind, problem)


def number_in(id: str) -> str:
    """Of the conversation that this trace belongs to. What comes after it makes the id unique."""
    return id.rpartition("-")[0]

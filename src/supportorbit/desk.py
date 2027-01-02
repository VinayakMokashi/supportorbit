"""Where a conversation begins: who is writing?"""

import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from supportorbit.agent import Conversation
from supportorbit.cache import Cache
from supportorbit.config import APP_DB, MEMORY, SUPPORT_SYSTEM
from supportorbit.history import made_up_past
from supportorbit.kb.index import Index, open_index
from supportorbit.llm import LLM
from supportorbit.mcp_client import ToolBox, open_tools
from supportorbit.memory import Channel, Memory, Source
from supportorbit.support_system import today
from supportorbit.synthetic import load
from supportorbit.tools import savable
from supportorbit.tracing import Traces


class BadAddress(Exception):
    """Nobody can write to us from there. The text of the error is written for the customer."""


@dataclass(frozen=True)
class Desk:
    index: Index
    llm: LLM
    tools: ToolBox
    memory: Memory
    cache: Cache
    traces: Traces
    clock: Callable[[], datetime] = lambda: datetime.now(UTC)
    move_past: Callable[[date], None] = lambda today: None  # the days of the made-up past count from today

    def open(self, channel: Channel, address: str, source: Source = "live") -> Conversation:
        """A conversation with whoever writes from there. Open it when their first message has arrived.

        `address` is the login in chat, or the sender's email address.
        """
        address = savable(address).strip()  # no other change: somebody could make up an address that only looks like Tom's
        person = self.memory.who_is(channel, address)
        if person is None and channel == "chat":
            raise BadAddress(f"There is no login {address!r}.")
        if person is None and not re.fullmatch(r"[^\s@]+@[^\s@]+", address):
            raise BadAddress(f"{address!r} is not an email address.")
        self.move_past(self.clock().date())  # every time, because the desk may be open for days
        return Conversation(
            # Somebody unknown gets a ticket if necessary, but nobody has checked who they are (P-28).
            customer_id=person.id if person else f"unverified: {address}",
            person=person,
            channel=channel,
            source=source,
            index=self.index,
            llm=self.llm,
            tools=self.tools,
            memory=self.memory,
            cache=self.cache,
            traces=self.traces,
            clock=self.clock,
        )


@contextmanager
def open_desk(llm: LLM | None = None, system: Path = SUPPORT_SYSTEM, memory: Path = MEMORY, app_db: Path = APP_DB) -> Iterator[Desk]:
    """Everything the agent needs. The tools run for as long as the `with` block lasts."""
    index, store = open_index(), Memory(memory)
    for customer in load(today()).customers:
        store.add_customer(customer)

    def move_past(today: date) -> None:
        company = load(today)
        # Tom's email of today is not part of the past, but its number is taken.
        store.set_history(made_up_past(company), last_number=len(company.conversations))

    with open_tools(system) as tools:
        yield Desk(index, llm or LLM(), tools, store, Cache(app_db), Traces(app_db), move_past=move_past)

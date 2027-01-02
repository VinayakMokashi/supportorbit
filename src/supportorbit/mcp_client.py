"""Our app's side of MCP: starts the server, asks which tools it has, and calls them. If the server ends, it starts it again."""

import json
import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from threading import Lock

from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import Client, ConnectionClosedError, StdioServerParameters

from supportorbit.config import SUPPORT_SYSTEM
from supportorbit.tools import UNAVAILABLE, savable

SERVER = ["-m", "supportorbit.mcp_server"]
LONGEST_WAIT = 20  # seconds for one call. Also for starting the server again, because then a customer is waiting
LONGEST_START = 120  # a busy computer can need a while until the server is ready


@dataclass(frozen=True)
class ToolCall:
    """One call, as the trace shows it."""

    name: str
    input: dict
    output: str  # JSON
    failed: bool


class ToolBox:
    def __init__(self, portal: BlockingPortal, server: StdioServerParameters):
        self._portal, self._server = portal, server
        self._connection = self._client = None
        self._lock = Lock()  # several customers can find out at the same time that the server has ended
        self.descriptions: list[dict] = []

    def start(self) -> None:
        # What the model gets to know about each tool: exactly what the server says, and nothing else.
        self.descriptions = [
            {"name": tool.name, "description": tool.description, "input_schema": tool.input_schema}
            for tool in self._portal.call(self._connected(LONGEST_START).list_tools).tools
        ]

    def call(self, name: str, input: dict, customer_id: str, conversation_id: str | None = None) -> ToolCall:
        added, client = {"customer_id": customer_id, "conversation_id": conversation_id}, None
        try:
            name, input, added = without_half_emojis([name, input, added])
            client = self._connected(LONGEST_WAIT)
            result = self._portal.call(partial(client.call_tool, name, input, LONGEST_WAIT, meta=added))
        except Exception as problem:  # whatever it is, the model gets an answer, and the conversation goes on
            logging.exception("The tool %s gave no answer", name)
            if client and isinstance(problem, ConnectionClosedError):
                self.disconnect(client)  # the next call starts the server again. But nobody repeats this one: it could open a second ticket
            return ToolCall(name, input, json.dumps(UNAVAILABLE), failed=True)
        text = "\n".join(part.text for part in result.content if part.type == "text")
        return ToolCall(name, input, text, bool(result.is_error))

    def _connected(self, longest: int) -> Client:
        """The way to the server. If there is none, this starts the server and waits until it is ready."""
        with self._lock:
            if self._client is None:
                if self.descriptions:
                    logging.warning("The program with the tools has ended. Our app starts it again.")
                connection = self._portal.wrap_async_context_manager(Client(self._server, read_timeout_seconds=longest))
                self._client, self._connection = connection.__enter__(), connection
            return self._client

    def disconnect(self, ended: Client | None = None) -> None:
        """At the end, or because this one leads nowhere any more. If others have noticed that first, there is a new one already."""
        with self._lock:
            if self._client is None or ended not in (None, self._client):
                return
            connection, self._client = self._connection, None
        # A `with` would tell the library about an error in our own code. It would wrap that in a group of
        # errors, which no `except RuntimeError` catches.
        try:
            connection.__exit__(None, None, None)
        except Exception:  # it broke long before, and the calls have shown that. An error of our own matters more
            logging.exception("The connection to the tools had broken")


def without_half_emojis(value):
    """Nobody can send them. The library would end the connection, and the tools would be off for everybody."""
    return json.loads(savable(json.dumps(value, ensure_ascii=False)))


@contextmanager
def open_tools(system: Path = SUPPORT_SYSTEM, program: list[str] | None = None) -> Iterator[ToolBox]:
    """Runs the server for as long as the `with` block lasts. Only the evals bring a program of their own: on another day, or with a lookup that fails."""
    server = StdioServerParameters(command=sys.executable, args=[*(program or SERVER), str(system)])
    # The library works with async functions and the rest of our app does not. A portal is a thread
    # of its own that runs them for us.
    with start_blocking_portal() as portal:
        tools = ToolBox(portal, server)
        try:
            tools.start()
        except Exception as problem:
            tools.disconnect()
            raise RuntimeError("The program with the tools does not start. If it said why, that stands above.") from problem
        try:
            yield tools
        finally:
            tools.disconnect()

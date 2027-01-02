"""Our app's side of MCP: starts the server, asks which tools it has, and calls them."""

import json
import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import Client, StdioServerParameters

from supportorbit.config import SUPPORT_SYSTEM
from supportorbit.tools import UNAVAILABLE, savable

SERVER = ["-m", "supportorbit.mcp_server"]
LONGEST_WAIT = 20  # seconds for one call
LONGEST_START = 120  # a busy computer can need a while until the server is ready


@dataclass(frozen=True)
class ToolCall:
    """One call, as the trace shows it."""

    name: str
    input: dict
    output: str  # JSON
    failed: bool


class ToolBox:
    def __init__(self, portal: BlockingPortal, client: Client):
        self._portal, self._client = portal, client
        # What the model gets to know about each tool: exactly what the server says, and nothing else.
        self.descriptions = [
            {"name": tool.name, "description": tool.description, "input_schema": tool.input_schema}
            for tool in portal.call(client.list_tools).tools
        ]

    def call(self, name: str, input: dict, customer_id: str, conversation_id: str | None = None) -> ToolCall:
        added = {"customer_id": customer_id, "conversation_id": conversation_id}
        try:
            name, input, added = without_half_emojis([name, input, added])
            result = self._portal.call(partial(self._client.call_tool, name, input, LONGEST_WAIT, meta=added))
        except Exception:  # whatever it is, the model gets an answer, and the conversation goes on
            logging.exception("The tool %s gave no answer", name)
            return ToolCall(name, input, json.dumps(UNAVAILABLE), failed=True)
        text = "\n".join(part.text for part in result.content if part.type == "text")
        return ToolCall(name, input, text, bool(result.is_error))


def without_half_emojis(value):
    """Nobody can send them. The library would end the connection, and the tools would be off for everybody."""
    return json.loads(savable(json.dumps(value, ensure_ascii=False)))


@contextmanager
def open_tools(system: Path = SUPPORT_SYSTEM, program: list[str] | None = None) -> Iterator[ToolBox]:
    """Runs the server for as long as the `with` block lasts. Only the evals bring a program of their own, which lives on another day."""
    server = StdioServerParameters(command=sys.executable, args=[*(program or SERVER), str(system)])
    # The library works with async functions and the rest of our app does not. A portal is a thread
    # of its own that runs them for us.
    with start_blocking_portal() as portal:
        connection = portal.wrap_async_context_manager(Client(server, read_timeout_seconds=LONGEST_START))
        try:
            client = connection.__enter__()
        except Exception as problem:
            raise RuntimeError("The program with the tools does not start. If it said why, that stands above.") from problem
        try:
            yield ToolBox(portal, client)
        finally:
            # A `with` would tell the library about an error in our own code. It would wrap that in a group of
            # errors, which no `except RuntimeError` catches.
            try:
                connection.__exit__(None, None, None)
            except Exception:  # it broke long before, and the calls have shown that. An error of our own matters more
                logging.exception("The connection to the tools had broken")

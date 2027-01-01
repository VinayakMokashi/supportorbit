"""The MCP server: offers the two tools of docs/tools.md to our app.

It is a program of its own, started by the app. The two talk through stdin and stdout, so nothing
in here prints.
"""

import json
import logging
import sqlite3
import sys
from contextlib import suppress
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
from mcp.types import CallToolResult, TextContent
from pydantic import Field

from supportorbit import tools
from supportorbit.support_system import refresh, today

LOOKUP_ORDER = (
    "Look up one of the customer's own orders. Returns its status and the date that matters: the next renewal, the "
    "last day of the plan, or the delivery. Look it up again for every answer about an order, because it may have "
    "changed. Not for general questions about plans or prices."
)
CREATE_TICKET = (
    "Open a support ticket, so that a person on the team takes care of something. Returns the ticket number and how "
    "soon a person replies. One message of the customer leads to one ticket at most: if it holds several problems, "
    "list them all and use the highest priority that fits one of them. Nobody can change an open ticket. To add "
    "something important, open another one that names the first."
)
SUMMARY = (
    "What a person needs to know to start without asking the customer again: whether they wrote in chat or by email; "
    "what they want, quoted word for word, but with [left out] in place of every password, card number and security "
    "code; what happened so far, with the numbers of earlier tickets; what you looked up; and why a person is needed. "
    "Write down what nobody has checked as the customer's claim, not as a fact. Call them \"the customer\", never \"he\" "
    "or \"she\": a name does not tell you which is right."
)
PRIORITY = "How soon a person replies: " + ", ".join(f"{name} means within {time}" for name, time in tools.REPLY_WITHIN.items())

INVALID_CALL = tools.INVALID_CALL | {
    "message": "There is no tool with this name, or a part of the call is missing or has the wrong type."
}
ANSWERS = {"not_verified", "invalid_order_id", "order_not_found"}  # the tool did its job. Any other error is a failure


class Server(MCPServer):
    """Gives every error the form that docs/tools.md promises. The library's own words are no JSON, and name its parts."""

    async def call_tool(self, name: str, arguments: dict, context: Context | None = None) -> CallToolResult:
        try:
            return await super().call_tool(name, arguments, context)
        except UnexpectedToolError:
            logging.exception("The tool %s crashed", name)
            return answer(tools.UNAVAILABLE)
        except ToolError:  # it never reached our function
            return answer(INVALID_CALL)


def make_server(system: Path) -> Server:
    """`system` is the file with the company's orders and tickets."""
    server = Server("support-system", log_level="ERROR")
    day = today()

    def keep_dates_right() -> None:
        """The dates of the made-up orders count from today, and this program may run for days."""
        nonlocal day
        if day != today():
            with suppress(sqlite3.Error):  # the next call tries again
                refresh(today(), system)
                day = today()

    @server.tool(description=LOOKUP_ORDER)
    def lookup_order(
        order_id: Annotated[str, Field(description="The order number: five digits")],
        context: Context,
    ) -> CallToolResult:
        keep_dates_right()
        return answer(tools.lookup_order(order_id, sent_by_app(context, "customer_id"), system))

    @server.tool(description=CREATE_TICKET)
    def create_ticket(
        summary: Annotated[str, Field(description=SUMMARY)],
        priority: Annotated[str, Field(description=PRIORITY, json_schema_extra={"enum": list(tools.REPLY_WITHIN)})],
        context: Context,
    ) -> CallToolResult:
        customer, conversation = sent_by_app(context, "customer_id"), sent_by_app(context, "conversation_id")
        return answer(tools.create_ticket(summary, priority, customer, conversation, system))

    return server


def sent_by_app(context: Context, name: str) -> str | None:
    """What our app adds to a call. The model does not know about it."""
    return (context.request_context.meta or {}).get(name)


def answer(result: dict) -> CallToolResult:
    failed = "error" in result and result["error"] not in ANSWERS
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result))], is_error=failed)


if __name__ == "__main__":
    system = Path(sys.argv[1])
    refresh(today(), system)
    make_server(system).run()

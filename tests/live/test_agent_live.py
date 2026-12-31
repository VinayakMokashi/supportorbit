"""An order question and a new problem, with the real model and the real MCP server. Costs less than a cent."""

import json
import re
from datetime import date

import pytest

from supportorbit.agent import Conversation
from supportorbit.kb.index import build_index, open_index
from supportorbit.llm import LLM
from supportorbit.mcp_client import open_tools
from supportorbit.support_system import today

pytestmark = pytest.mark.live


@pytest.fixture
def tom(tmp_path):
    build_index(index_folder=tmp_path / "index")
    index = open_index(index_folder=tmp_path / "index")
    with open_tools(tmp_path / "system.db") as tools:
        yield Conversation("C-101", index, LLM(), tools, today())


def test_an_order_question_and_then_a_problem_that_needs_a_ticket(tom):
    reply = tom.reply("What's the status of my order #48213?")
    [call] = reply.calls
    order = json.loads(call.output)
    assert (call.name, order["status"]) == ("lookup_order", "active")
    renewal = date.fromisoformat(order["date"])
    assert "active" in reply.text and re.search(rf"\b{renewal.day}\b", reply.text) and f"{renewal:%B}" in reply.text

    reply = tom.reply("Thanks! Something else: since yesterday, my clients get every invoice twice. I only press Send once.")
    [call] = reply.calls
    ticket = json.loads(call.output)
    assert call.name == "create_ticket" and "twice" in call.input["summary"]
    assert ticket["ticket_id"] in reply.text and ticket["reply_within"] in reply.text

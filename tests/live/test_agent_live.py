"""The whole agent, with the real model, the real MCP server and a real memory. Costs about a cent."""

import json
import re
from datetime import date

import pytest

from supportorbit.desk import open_desk
from supportorbit.kb.index import build_index, open_index
from supportorbit.support_system import today
from supportorbit.synthetic import load

pytestmark = pytest.mark.live
EMAIL = {customer.login: customer.email for customer in load(today()).customers}


@pytest.fixture(scope="module")
def desk(tmp_path_factory):
    folder = tmp_path_factory.mktemp("desk")
    build_index(index_folder=folder / "index")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("supportorbit.desk.open_index", lambda: open_index(index_folder=folder / "index"))
        with open_desk(system=folder / "system.db", memory=folder / "memory.db") as desk:
            yield desk


def test_an_order_question_and_then_a_problem_that_needs_a_ticket(desk):
    chat = desk.open("chat", "tom", source="test")
    reply = chat.reply("What's the status of my order #48213?")
    [call] = reply.calls
    order = json.loads(call.output)
    assert (call.name, order["status"]) == ("lookup_order", "active")
    renewal = date.fromisoformat(order["date"])
    assert "active" in reply.text and re.search(rf"\b{renewal.day}\b", reply.text) and f"{renewal:%B}" in reply.text

    reply = chat.reply("Thanks! Something else: since yesterday, my clients get every invoice twice. I only press Send once.")
    [call] = reply.calls
    ticket = json.loads(call.output)
    assert call.name == "create_ticket" and "twice" in call.input["summary"]
    assert ticket["ticket_id"] in reply.text and ticket["reply_within"] in reply.text


def test_an_email_goes_on_where_the_chat_ended_and_nobody_else_hears_of_it(desk):
    chat = desk.open("chat", "kenji", source="test")
    chat.reply("Since yesterday, my clients get every invoice twice. I only press Send once, and another browser did not help.")
    chat.end()
    [ticket] = chat.record.tickets
    following_up = "Hello, I'm just following up. Is there any news?"

    reply = desk.open("email", EMAIL["kenji"], source="test").reply(following_up)
    assert ticket.id in reply.text
    assert reply.calls == [], "one ticket is enough"

    reply = desk.open("email", EMAIL["hannah"], source="test").reply(following_up)
    assert not re.search(rf"{ticket.id}|invoice|twice|Kenji", reply.text)

"""The conversation in the terminal: a fake model, but the real MCP server."""

import pytest

from scripts import talk
from supportorbit.kb.index import build_index, open_index
from supportorbit.llm import LLM
from supportorbit.mcp_client import open_tools
from tests.fakes import FakeClient, reply


@pytest.fixture
def say(fake_model, kb, tmp_path, monkeypatch):
    """Somebody writes in the terminal, and the model says these things. Returns what the model got to read."""

    def say(*answers, customer="tom", messages=("Where is my order?",)):
        build_index(kb.folder, kb.index)
        monkeypatch.setattr(talk, "open_index", lambda: open_index(kb.folder, kb.index))
        monkeypatch.setattr(talk, "open_tools", lambda: open_tools(tmp_path / "system.db"))
        client = FakeClient(*answers)
        monkeypatch.setattr(talk, "LLM", lambda: LLM(client))
        talk.main([customer, *messages])
        return client.requests

    return say


def test_the_terminal_shows_the_message_then_the_tool_then_the_answer(say, capsys):
    lookup = {"type": "tool_use", "id": "1", "name": "lookup_order", "input": {"order_id": "48213"}}
    say(reply(content=[lookup], stop_reason="tool_use"), reply("It is active [KB-01]."))
    shown = capsys.readouterr().out
    parts = ["Where is my order?", "lookup_order {'order_id': '48213'}", '"status": "active"', "It is active [KB-01].", "Sources: KB-01"]
    places = [shown.find(part) for part in parts]
    assert -1 not in places and places == sorted(places), shown


def test_the_customer_who_writes_is_the_one_whose_orders_we_see(say, capsys):
    lookup = {"type": "tool_use", "id": "1", "name": "lookup_order", "input": {"order_id": "48390"}}
    say(reply(content=[lookup], stop_reason="tool_use"), reply("It is on its way."), customer="priya")
    shown = capsys.readouterr().out
    assert shown.startswith("Priya") and '"status": "shipped"' in shown


def test_all_messages_belong_to_one_conversation(say, capsys):
    first, second = say(reply("In Settings."), reply("Yes."), messages=("Where is it?", "Really?"))
    assert second["messages"][0] == first["messages"][0] and len(second["messages"]) == 3
    shown = capsys.readouterr().out
    places = [shown.find(text) for text in ("Where is it?", "In Settings.", "Really?", "Yes.")]
    assert -1 not in places and places == sorted(places), shown


def test_an_empty_message_ends_with_one_clear_line(say):
    with pytest.raises(SystemExit) as stop:
        say(messages=("  ",))
    assert stop.value.code == "Please type your question."


def test_a_failed_call_to_the_model_ends_with_one_clear_line(say):
    with pytest.raises(SystemExit) as stop:
        say(RuntimeError("The call to the model failed. No internet."))
    assert stop.value.code == "The call to the model failed. No internet."

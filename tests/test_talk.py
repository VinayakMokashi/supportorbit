"""The conversation in the terminal: a fake model, but the real MCP server and the real memory."""

import sqlite3

import pytest

from scripts import talk
from supportorbit.desk import open_desk
from supportorbit.llm import LLM
from supportorbit.memory import Memory
from tests.fakes import FakeClient, note, reply, wants


@pytest.fixture
def say(fake_model, kb, tmp_path, monkeypatch):
    """Somebody writes in the terminal, and the model says these things. Returns what the model got to read."""

    def say(*answers, sender="tom", messages=("Where is my order?",)):
        monkeypatch.setattr("supportorbit.desk.open_index", kb.in_memory)
        client = FakeClient(*answers)
        monkeypatch.setattr(talk, "open_desk", lambda: open_desk(LLM(client), *(tmp_path / f"{name}.db" for name in ("system", "memory", "cache"))))
        talk.main([sender, *messages])
        return client.requests

    return say


def in_this_order(shown: str, *parts: str) -> bool:
    places = [shown.find(part) for part in parts]
    return -1 not in places and places == sorted(places)


def test_the_terminal_shows_everything_in_the_order_in_which_it_happened(say, capsys):
    say(wants("lookup_order", order_id="48213"), reply("It is active [KB-01]."), note(issue="Asks about the order."))
    shown = capsys.readouterr().out
    assert in_this_order(
        shown,
        "--- tom, by chat:\n\nWhere is my order?\n",
        "--- What the agent knows at the beginning of V-12:\n\nTom Reyes is writing, in the chat.",
        "--- The agent:",
        "lookup_order {'order_id': '48213'}",
        '"status": "active"',
        "It is active [KB-01].",
        "Sources: KB-01",
        "--- The note for the next time:\n\nissue: Asks about the order.\ntried: Cleared the filters.\nsummary: A person looks into it.\n",
    ), shown


def test_the_customer_who_writes_is_the_one_whose_orders_we_see(say, capsys):
    say(wants("lookup_order", order_id="48390"), reply("It is on its way."), note(), sender="priya")
    shown = capsys.readouterr().out
    assert "Priya Nair is writing" in shown and '"status": "shipped"' in shown


def test_whoever_starts_it_sees_our_log(say, monkeypatch):
    seen = []
    monkeypatch.setattr(talk, "show_log", lambda: seen.append("log"))
    say(reply("In Settings."), note())
    assert seen == ["log"]


def test_all_messages_belong_to_one_conversation(say, capsys):
    first, second, _ = say(reply("In Settings."), reply("Yes."), note(), messages=("Where is it?", "Really?"))
    assert second["messages"][0] == first["messages"][0] and len(second["messages"]) == 3
    shown = capsys.readouterr().out
    assert in_this_order(shown, "Where is it?", "In Settings.", "Really?", "Yes.", "The note for the next time"), shown
    assert shown.count("What the agent knows") == 1


def test_the_next_command_goes_on_where_this_one_ended(say, capsys, tmp_path):
    say(reply("Sorry to hear that."), note(issue="Every invoice goes out twice.", unanswered=True))
    assert Memory(tmp_path / "memory.db").conversations("C-101", "live")[0].ended
    capsys.readouterr()
    say(reply("Hello again."), note(), sender="tom.reyes@example.com", messages=("Any news?",))
    shown = capsys.readouterr().out
    assert in_this_order(
        shown,
        "--- tom.reyes@example.com, by email:\n\nAny news?\n",
        "--- What the agent knows at the beginning of V-13:\n\nTom Reyes is writing, by email.",
        'channel="chat" ended="something was still open">\nAbout: Every invoice goes out twice.',
        "Hello again.",
    ), shown


@pytest.mark.parametrize(
    ("answers", "sender", "message", "line"),
    [
        ([RuntimeError("The call to the model failed. No internet.")], "tom", "Hello?", "The call to the model failed. No internet."),
        ([sqlite3.OperationalError("database is locked")], "tom", "Hello?", "database is locked"),
        ([], "nobody", "Hello?", "There is no login 'nobody'."),
        ([], "tom", "  ", "Please type your question."),
    ],
)
def test_what_goes_wrong_ends_with_one_clear_line(say, answers, sender, message, line):
    with pytest.raises(SystemExit) as stop:
        say(*answers, sender=sender, messages=(message,))
    assert stop.value.code == line

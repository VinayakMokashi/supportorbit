"""The made-up past: does the memory hold exactly what the data says?"""

import sqlite3
from contextlib import closing
from datetime import UTC, date, datetime, timedelta

import pytest

from supportorbit.briefing import what_we_know
from supportorbit.history import made_up_past
from supportorbit.memory import Memory
from supportorbit.synthetic import load

TODAY = date(2026, 12, 31)
NOW = datetime(2026, 12, 31, 9, 30, tzinfo=UTC)
TOM = "C-101"


@pytest.fixture
def memory(tmp_path):
    memory = Memory(tmp_path / "memory.db")
    memory.set_history(made_up_past(load(TODAY)), last_number=11)
    return memory


def test_every_made_up_conversation_is_part_of_the_past(memory):
    company = load(TODAY)
    tickets = {ticket.id: ticket for ticket in company.tickets}
    past = [talk for talk in company.conversations if talk.result]
    assert len(past) == len(company.conversations) - 1, "Tom's email of today is a question for our agent"
    for talk in past:
        [record] = [record for record in memory.conversations(talk.customer, "live") if record.id == talk.id]
        assert (record.customer, record.channel, record.source, record.started) == (talk.customer, talk.channel, "history", talk.started)
        assert [(message.sender, message.text) for message in record.messages] == [(m.sender, m.text) for m in talk.messages]
        assert (record.issue, record.tried) == (talk.note.issue, talk.note.tried)
        assert (record.summary, record.solved) == (talk.note.summary, talk.note.solved)
        assert record.noted == len(record.messages), "the note covers all of it"
        assert not any("our app failed" in line.lower() for line in what_we_know(record, NOW, []))
        assert record.result == talk.result, "the rule and the data say different things"
        assert record.started <= record.messages[-1].sent == record.ended
        assert [ticket.id for ticket in record.tickets] == list(talk.tickets)
        for ticket in record.tickets:
            assert (ticket.priority, ticket.opened.date()) == (tickets[ticket.id].priority, tickets[ticket.id].opened)
            assert ticket.opened == record.messages[-1].sent, "the data only knows the day, so we take the end of the conversation"
            assert (ticket.closed and ticket.closed.date()) == tickets[ticket.id].closed


def test_new_conversations_get_numbers_after_the_made_up_ones(memory):
    assert memory.start("C-107", "chat", "live", "Hi", NOW).id == "V-12"


def test_numbers_begin_after_the_last_one_even_if_there_is_no_past(tmp_path):
    """SQLite only counts from the first line on. Without one, a new conversation got the number of an old one, and its ticket."""
    memory = Memory(tmp_path / "memory.db")
    memory.set_history([], last_number=11)
    memory.set_history([], last_number=5)  # never back again
    assert memory.start("C-107", "chat", "live", "Hi", NOW).id == "V-12"
    with closing(sqlite3.connect(tmp_path / "memory.db")) as db:
        assert db.execute("SELECT * FROM sqlite_sequence").fetchall() == [("conversations", 12)], "one line, however often the past moves"


def test_the_next_day_the_past_moves_along_and_our_own_conversations_stay(memory):
    ours = memory.start(TOM, "email", "live", "Any news?", NOW)
    ours.issue = "Asks for news."
    memory.save(ours)
    memory.set_history(made_up_past(load(TODAY + timedelta(days=1))), last_number=11)
    first, second = memory.conversations(TOM, "live")
    assert {first.id, second.id} == {"V-10", ours.id}
    [toms_chat] = [record for record in (first, second) if record.id == "V-10"]
    assert toms_chat.started.date() == TODAY, "it is always yesterday's"
    assert ours in (first, second)
    assert memory.start(TOM, "chat", "live", "Hi", NOW + timedelta(days=1)).id == "V-13"

"""What the memory keeps, and who gets to see it."""

import sqlite3
from contextlib import closing
from dataclasses import fields, replace
from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from supportorbit.config import ROOT
from supportorbit.memory import Memory, Message, Person, Record, Ticket
from supportorbit.synthetic import load
from tests.test_tools_doc import table

NOW = datetime(2026, 12, 31, 9, 30, tzinfo=UTC)
TOM, PRIYA = "C-101", "C-102"
TICKET = Ticket("T-1011", "normal", NOW)


@pytest.fixture
def memory(tmp_path):
    return Memory(tmp_path / "new folder" / "memory.db")


def filled(record: Record) -> Record:
    """The same conversation, with something in every field."""
    return replace(
        record,
        messages=[
            Message("customer", "The export is empty.\nWhy? \U0001f642", NOW),
            Message("agent", "I've opened ticket T-1011.", NOW + timedelta(seconds=5)),
        ],
        tickets=[Ticket("T-1011", "normal", NOW + timedelta(seconds=4), NOW + timedelta(days=1), "Asks for a person", "T-1008")],
        issue="The export is empty.",
        tried="Cleared the filters.",
        summary="A person looks into it.",
        escalated=True,
        unanswered=True,
        solved=True,
    )


def test_a_record_comes_back_exactly_as_it_was_saved(memory):
    record = filled(memory.start(TOM, "email", "live", NOW))
    memory.save(record)
    assert memory.conversations(TOM) == [record]
    later = NOW + timedelta(hours=1)
    memory.end(record, later)
    ended = replace(record, ended=later, result="escalated")
    assert memory.conversations(TOM) == [ended]
    for part in (ended, *ended.messages, *ended.tickets):
        assert all(getattr(part, field.name) for field in fields(part)), "an empty field proves nothing"


def test_a_new_conversation_is_there_at_once_and_empty(memory):
    record = memory.start(TOM, "chat", "live", NOW)
    assert record == Record("V-01", TOM, "chat", "live", NOW)
    assert memory.conversations(TOM) == [record]


def test_a_conversation_can_be_saved_again_and_again(memory):
    record = memory.start(TOM, "chat", "live", NOW)
    memory.save(record)
    longer = filled(record)
    memory.save(longer)
    memory.save(longer)
    assert memory.conversations(TOM) == [longer]


def test_an_older_copy_takes_nothing_away(memory):
    record = memory.start(TOM, "chat", "live", NOW)
    memory.save(filled(record))
    memory.save(record)
    [kept] = memory.conversations(TOM)
    assert (kept.messages, kept.tickets) == (filled(record).messages, filled(record).tickets)


def test_nobody_gets_the_conversation_of_somebody_else(memory):
    toms = filled(memory.start(TOM, "chat", "live", NOW))
    memory.save(toms)
    assert memory.conversations(PRIYA) == [] and memory.conversations("") == []
    with pytest.raises(LookupError, match="C-102 has no conversation V-01"):
        memory.save(replace(toms, customer=PRIYA, summary="Changed."))
    assert memory.conversations(TOM) == [toms]


def test_two_conversations_can_have_tickets_with_the_same_number(memory):
    """The numbers come from the company's system. If its file is deleted, they start again."""
    toms, priyas = (replace(memory.start(who, "chat", "live", NOW), tickets=[TICKET]) for who in (TOM, PRIYA))
    memory.save(toms)
    memory.save(priyas)
    assert (memory.conversations(TOM), memory.conversations(PRIYA)) == ([toms], [priyas])


def test_a_deleted_conversation_is_gone_and_its_number_is_never_used_again(memory, tmp_path):
    """The tickets in the company's system name the conversation that they came from."""
    record = memory.start(TOM, "chat", "live", NOW)
    memory.save(filled(record))
    with closing(sqlite3.connect(tmp_path / "new folder" / "memory.db")) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("DELETE FROM conversations")
        assert db.execute("SELECT (SELECT count(*) FROM messages), (SELECT count(*) FROM tickets)").fetchone() == (0, 0)
    assert (record.id, memory.start(PRIYA, "chat", "live", NOW).id) == ("V-01", "V-02")


def test_the_newest_conversations_come_first(memory):
    for hours in (3, 1, 2, 5, 4):
        memory.start(TOM, "chat", "live", NOW - timedelta(hours=hours))
    memory.start(PRIYA, "chat", "live", NOW)
    assert [record.id for record in memory.conversations(TOM)] == ["V-02", "V-03", "V-01", "V-05", "V-04"]
    assert [record.id for record in memory.conversations(TOM, newest=2)] == ["V-02", "V-03"]


def test_a_customer_is_known_by_login_and_by_email_address(memory):
    customers = load(date(2026, 12, 31)).customers
    for customer in customers:
        memory.add_customer(customer)
        memory.add_customer(customer)
    for customer in customers:
        person = Person(customer.id, customer.name)
        assert memory.who_is("chat", customer.login) == person
        assert memory.who_is("email", f" {customer.email.upper()}\n") == person
        assert memory.who_is("chat", customer.email) is None, "an email address is not a login"
    assert memory.who_is("email", "somebody@example.com") is None


def test_an_address_counts_only_as_long_as_it_is_on_the_account(memory):
    tom, priya, *_ = load(date(2026, 12, 31)).customers
    memory.add_customer(tom)
    memory.add_customer(replace(tom, email="new@example.com"))
    assert memory.who_is("email", tom.email) is None and memory.who_is("email", "new@example.com").id == tom.id
    with pytest.raises(sqlite3.IntegrityError):  # and nobody can take over the address of somebody else
        memory.add_customer(replace(priya, email="New@example.com"))
    assert memory.who_is("email", "new@example.com").id == tom.id and memory.who_is("chat", priya.login) is None


def test_opening_the_memory_again_keeps_everything(memory, tmp_path):
    record = filled(memory.start(TOM, "chat", "live", NOW))
    memory.save(record)
    again = Memory(tmp_path / "new folder" / "memory.db")
    assert again.conversations(TOM) == [record]
    assert again.start(TOM, "chat", "live", NOW).id == "V-02"


def test_a_save_that_fails_changes_nothing(memory):
    record = memory.start(TOM, "chat", "live", NOW)
    broken = replace(record, summary="Changed.", messages=[Message("robot", "Hi", NOW)])
    with pytest.raises(sqlite3.IntegrityError):
        memory.save(broken)
    assert memory.conversations(TOM) == [record]


def test_the_tables_refuse_words_that_we_do_not_know(memory, tmp_path):
    for channel, source in (("fax", "live"), ("chat", "other")):
        with pytest.raises(sqlite3.IntegrityError):
            memory.start(TOM, channel, source, NOW)
    with closing(sqlite3.connect(tmp_path / "new folder" / "memory.db")) as db:
        assert db.execute("SELECT count(*) FROM conversations").fetchone() == (0,)


@pytest.mark.parametrize("nobody", [None, "", "tom", "C-1", "C-101 ", "unverified", "unverified: ", "unverified:  "])
def test_a_conversation_always_belongs_to_somebody(memory, nobody):
    """If two strangers were both called "unverified", one could read what the other wrote."""
    with pytest.raises(sqlite3.IntegrityError):
        memory.start(nobody, "email", "live", NOW)


def test_a_stranger_gets_a_record_of_their_own(memory):
    ann, ben = (memory.start(f"unverified: {name}@example.com", "email", "live", NOW) for name in ("ann", "ben"))
    assert (memory.conversations(ann.customer), memory.conversations(ben.customer)) == ([ann], [ben])


# --- how a conversation ends -------------------------------------------------


@pytest.mark.parametrize(
    ("what_happened", "result"),
    [
        ({}, "resolved"),
        ({"solved": True}, "resolved"),
        ({"unanswered": True}, "open"),
        ({"tickets": [TICKET]}, "open"),
        ({"tickets": [TICKET], "solved": True}, "open"),
        ({"tickets": [TICKET], "escalated": True}, "escalated"),
        ({"escalated": True}, "escalated"),
        ({"escalated": True, "unanswered": True, "solved": True}, "escalated"),
    ],
)
def test_every_conversation_ends_with_the_result_from_the_policy(memory, what_happened, result):
    record = replace(memory.start(TOM, "chat", "live", NOW), **what_happened)
    memory.save(record)
    assert memory.conversations(TOM)[0].result is None, "it is not over yet"
    memory.end(record, NOW + timedelta(hours=1))
    [ended] = memory.conversations(TOM)
    assert (ended.result, ended.ended) == (result, NOW + timedelta(hours=1))


def test_a_new_conversation_ends_the_one_before_but_nobody_elses(memory):
    chat, priyas = memory.start(TOM, "chat", "live", NOW), memory.start(PRIYA, "chat", "live", NOW)
    memory.start(TOM, "email", "live", NOW + timedelta(minutes=5))
    email, ended = memory.conversations(TOM)
    assert (ended.id, ended.ended, ended.result) == (chat.id, NOW + timedelta(minutes=5), "resolved")
    assert email.ended is None and memory.conversations(PRIYA) == [priyas]
    assert [memory.has_ended(record) for record in (chat, email, priyas)] == [True, False, False]


def test_a_conversation_ends_after_a_day_of_silence(memory):
    record = memory.start(TOM, "chat", "live", NOW)
    record.messages.append(Message("customer", "Hello?", NOW + timedelta(hours=3)))
    memory.save(record)
    memory.end_silent(NOW + timedelta(hours=26, minutes=59))
    assert not memory.has_ended(record)
    memory.end_silent(NOW + timedelta(hours=27))
    [ended] = memory.conversations(TOM)
    assert (ended.ended, ended.result) == (NOW + timedelta(hours=27), "resolved")
    memory.end_silent(NOW + timedelta(hours=60))
    assert memory.conversations(TOM) == [ended], "it only ends once"


def test_times_from_another_time_zone_are_understood(memory):
    """9:30 in London is 15:00 in India. As a text, "15:00" would come later than "10:30"."""
    india = timezone(timedelta(hours=5, minutes=30))
    first, second = memory.start(TOM, "chat", "live", NOW.astimezone(india)), memory.start(TOM, "chat", "live", NOW + timedelta(hours=1))
    assert [record.id for record in memory.conversations(TOM)] == [second.id, first.id]
    second.messages.append(Message("customer", "Hello?", (NOW + timedelta(hours=1)).astimezone(india)))
    memory.save(second)
    memory.end_silent((NOW + timedelta(hours=25)).astimezone(india))
    assert memory.has_ended(second)


def test_a_note_that_comes_late_still_counts(memory):
    record = memory.start(TOM, "chat", "live", NOW)
    memory.end(record, NOW)
    memory.save(replace(record, unanswered=True, summary="Nobody knew the answer."))
    [ended] = memory.conversations(TOM)
    assert (ended.result, ended.summary) == ("open", "Nobody knew the answer.")


def test_nobody_can_end_the_conversation_of_somebody_else(memory):
    record = memory.start(TOM, "chat", "live", NOW)
    memory.end(replace(record, customer=PRIYA), NOW)
    assert not memory.has_ended(record)


def test_the_page_about_the_memory_names_every_table(memory, tmp_path):
    page = (ROOT / "docs" / "memory.md").read_text(encoding="utf-8")
    with closing(sqlite3.connect(tmp_path / "new folder" / "memory.db")) as db:
        tables = db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
        assert {name for (name,) in tables} == set(table(page, "Table"))

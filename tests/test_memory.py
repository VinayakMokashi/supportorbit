"""What the memory keeps, and who gets to see it."""

import hashlib
import sqlite3
from contextlib import closing
from copy import deepcopy
from dataclasses import fields, replace
from datetime import UTC, date, datetime, timedelta, timezone
from typing import get_args
from zoneinfo import ZoneInfo

import pytest

from supportorbit.config import ROOT
from supportorbit.memory import TABLES, VERSION, Memory, Message, OutOfDate, Person, Record, Result, Source, Ticket
from supportorbit.synthetic import load
from tests.test_tools_doc import table

NOW = datetime(2026, 12, 31, 9, 30, tzinfo=UTC)
MINUTE, HOUR = timedelta(minutes=1), timedelta(hours=1)
TOM, PRIYA = "C-101", "C-102"
TICKET = Ticket("T-1011", "normal", NOW)
ANSWER = Message("agent", "Set the dates again.", NOW + MINUTE)


@pytest.fixture
def file(tmp_path):
    return tmp_path / "new folder" / "memory.db"


@pytest.fixture
def memory(file):
    return Memory(file)


def start(memory, customer=TOM, now=NOW, channel="chat", source="live") -> Record:
    return memory.start(customer, channel, source, "The export is empty.\nWhy? \U0001f642", now)


def filled(record: Record) -> Record:
    """The same conversation, with something in every field."""
    return replace(
        record,
        messages=[*record.messages, ANSWER],
        tickets=[Ticket("T-1011", "normal", NOW + MINUTE, NOW + 30 * HOUR, "Asks for a person", "T-1008")],
        issue="The export is empty.",
        tried="Cleared the filters.",
        summary="A person looks into it.",
        escalated=True,
        unanswered=True,
        solved=True,
    )


# --- saving and reading


def test_a_record_comes_back_exactly_as_it_was_saved(memory):
    record = filled(start(memory, channel="email"))
    memory.save(record)
    assert memory.conversations(TOM) == [record]
    memory.end(record, NOW + HOUR)
    ended = replace(record, ended=NOW + HOUR, result="escalated")
    assert memory.conversations(TOM) == [ended]
    for part in (ended, *ended.messages, *ended.tickets):
        assert all(getattr(part, field.name) for field in fields(part)), "an empty field proves nothing"


def test_a_conversation_begins_with_a_message_and_is_there_at_once(memory):
    record = memory.start(TOM, "chat", "live", "Hi!", NOW)
    assert record == Record("V-01", TOM, "chat", "live", NOW, [Message("customer", "Hi!", NOW)])
    assert memory.conversations(TOM) == [record]


def test_a_conversation_can_be_saved_again_and_again(memory):
    record = start(memory)
    memory.save(record)
    memory.save(replace(filled(record), tickets=[TICKET]))
    longer = filled(record)  # in the meantime, a person took over the ticket and closed it
    longer.messages.append(Message("customer", "Thanks!", NOW + 2 * MINUTE))
    memory.save(longer)
    memory.save(longer)
    assert memory.conversations(TOM) == [longer]


def test_an_old_copy_takes_nothing_back(memory):
    """Say, the note about the first message is still being written while a person takes over after the second."""
    record = start(memory)
    old = deepcopy(record)
    memory.save(filled(record))
    another = replace(old, messages=[*old.messages, replace(ANSWER, text="Something else.")])
    for copy in (old, another):
        for change in (memory.save, lambda copy: memory.end(copy, NOW + HOUR)):
            with pytest.raises(OutOfDate, match="V-01"):
                change(copy)
    assert memory.conversations(TOM) == [filled(record)]


def test_a_handover_can_never_be_taken_back(memory):
    record = start(memory)
    memory.save(replace(record, escalated=True))
    memory.save(record)
    memory.end(record, NOW + HOUR)
    memory.save(record)
    assert memory.conversations(TOM)[0].result == "escalated"


def test_nobody_can_write_in_the_middle_of_a_read(memory, file, monkeypatch):
    """Otherwise a reader could get the new messages together with the old note."""
    record = start(memory)
    read = Memory._messages

    def interrupted(self, db, number):
        with closing(sqlite3.connect(file, timeout=0)) as other, pytest.raises(sqlite3.OperationalError, match="locked"):
            other.execute("UPDATE conversations SET summary = 'Changed.'")
        return read(self, db, number)

    monkeypatch.setattr(Memory, "_messages", interrupted)
    assert memory.conversations(TOM) == [record]


def test_a_save_that_fails_changes_nothing(memory):
    record = start(memory)
    broken = replace(record, summary="Changed.", messages=[*record.messages, ANSWER, Message("robot", "Hi", NOW)])
    with pytest.raises(sqlite3.IntegrityError):
        memory.save(broken)
    assert memory.conversations(TOM) == [record]


def test_half_an_emoji_becomes_a_question_mark(memory):
    """A browser can send that, and no database can save it."""
    ann = "unverified: ann\ud83d@example.com"
    record = memory.start(ann, "email", "live", "Help \ud83d", NOW)
    record.messages.append(Message("customer", "Hello \ud83d", NOW + MINUTE))
    record.issue = record.tried = record.summary = "Help \ud83d"
    record.tickets.append(replace(TICKET, reason="Help \ud83d"))
    memory.save(record)
    memory.save(record)
    [saved] = memory.conversations(ann)
    assert (saved.customer, [message.text for message in saved.messages]) == ("unverified: ann?@example.com", ["Help ?", "Hello ?"])
    assert (saved.issue, saved.tried, saved.summary, saved.tickets[0].reason) == ("Help ?",) * 4


def test_the_newest_conversations_come_first(memory):
    for hours in (3, 1, 2, 5, 4, 6):
        start(memory, now=NOW - hours * HOUR)
    start(memory, PRIYA)
    assert [record.id for record in memory.conversations(TOM)] == ["V-02", "V-03", "V-01", "V-05", "V-04"]
    assert [record.id for record in memory.conversations(TOM, newest=2)] == ["V-02", "V-03"]


# --- whose conversation it is


def test_nobody_gets_the_conversation_of_somebody_else(memory):
    toms = filled(start(memory))
    memory.save(toms)
    assert memory.conversations(PRIYA) == [] and memory.conversations("") == []
    for change in (memory.save, lambda record: memory.end(record, NOW + HOUR)):
        with pytest.raises(LookupError, match="C-102 has no conversation V-01"):
            change(replace(toms, customer=PRIYA, summary="Changed."))
    assert memory.has_ended(replace(toms, customer=PRIYA), NOW), "so nobody can go on with it"
    assert memory.conversations(TOM) == [toms]


@pytest.mark.parametrize(
    "nobody", ["", "tom", "C-1", "C-101 ", "C-1011", "unverified", "unverified: ", "unverified: None", "unverified: @"]
)
def test_a_conversation_always_belongs_to_somebody(memory, nobody):
    """If two strangers were both called "unverified", one could read what the other wrote."""
    with pytest.raises(sqlite3.IntegrityError):
        start(memory, nobody)


def test_every_stranger_has_conversations_of_their_own(memory):
    """In some searches, "_" stands for any letter and "%" for any text. Here, they are part of the address."""
    records = [start(memory, f"unverified: {name}@example.com", channel="email") for name in ("ann", "a_n", "%", "a*")]
    assert [memory.conversations(record.customer) for record in records] == [[record] for record in records]


def test_two_conversations_can_have_tickets_with_the_same_number(memory):
    """The numbers come from the company's system. If its file is deleted, they start again."""
    toms, priyas = (replace(start(memory, who), tickets=[TICKET]) for who in (TOM, PRIYA))
    memory.save(toms)
    memory.save(priyas)
    assert (memory.conversations(TOM), memory.conversations(PRIYA)) == ([toms], [priyas])


def test_a_deleted_conversation_is_gone_and_its_number_is_never_used_again(memory, file):
    """The tickets in the company's system name the conversation that they came from."""
    record = start(memory)
    memory.save(filled(record))
    with closing(sqlite3.connect(file)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("DELETE FROM conversations")
        assert db.execute("SELECT (SELECT count(*) FROM messages), (SELECT count(*) FROM tickets)").fetchone() == (0, 0)
    assert (record.id, start(memory, PRIYA).id) == ("V-01", "V-02")


# --- who is who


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
    for stranger in ("somebody@example.com", "", "tom.reyes\ud83d@example.com"):
        assert memory.who_is("email", stranger) is None
    assert memory.who_is("email", "\u212aenji.mori@example.com") is None, "not a K, but the sign for kelvin"


def test_an_address_counts_only_as_long_as_it_is_on_the_account(memory):
    tom, priya, *_ = load(date(2026, 12, 31)).customers
    memory.add_customer(tom)
    memory.add_customer(replace(tom, name="Tom R. Reyes", email="new@example.com"))
    assert memory.who_is("email", tom.email) is None
    assert memory.who_is("email", "new@example.com") == Person(tom.id, "Tom R. Reyes")
    with pytest.raises(sqlite3.IntegrityError):  # and nobody can take over the address of somebody else
        memory.add_customer(replace(priya, email="New@example.com"))
    assert memory.who_is("email", "new@example.com").id == tom.id and memory.who_is("chat", priya.login) is None


# --- how a conversation ends


@pytest.mark.parametrize(
    ("what_happened", "result"),
    [
        ({}, "resolved"),
        ({"solved": True}, "resolved"),
        ({"messages": [Message("customer", "Anybody there?", NOW)]}, "open"),
        ({"unanswered": True}, "open"),
        ({"tickets": [TICKET]}, "open"),
        ({"tickets": [replace(TICKET, closed=NOW + MINUTE)], "solved": True}, "open"),
        ({"tickets": [TICKET], "escalated": True}, "escalated"),
        ({"escalated": True}, "escalated"),
        ({"escalated": True, "unanswered": True, "solved": True}, "escalated"),
    ],
)
def test_every_conversation_ends_with_the_result_from_the_policy(memory, what_happened, result):
    memory.save(filled(start(memory, PRIYA)))  # what happened to somebody else makes no difference
    record = memory.start(TOM, "chat", "live", "Anybody there?", NOW)
    record = replace(record, **{"messages": [*record.messages, ANSWER]} | what_happened)
    memory.save(record)
    assert memory.conversations(TOM)[0].result is None, "it is not over yet"
    memory.end(record, NOW + HOUR)
    [ended] = memory.conversations(TOM)
    assert (ended.result, ended.ended) == (result, NOW + HOUR)
    assert memory.conversations(PRIYA)[0].ended is None


def test_what_happened_last_counts_even_if_nobody_saved_it_before(memory):
    record = start(memory)
    record.escalated = True
    memory.end(record, NOW + HOUR)
    assert memory.conversations(TOM)[0].result == "escalated"


def test_a_note_or_an_answer_that_comes_late_still_counts(memory):
    record = start(memory)
    memory.end(record, NOW)
    assert memory.conversations(TOM)[0].result == "open"
    record.messages.append(ANSWER)
    memory.save(record)
    assert memory.conversations(TOM)[0].result == "resolved"
    memory.save(replace(record, unanswered=True, summary="Nobody knew the answer."))
    [ended] = memory.conversations(TOM)
    assert (ended.result, ended.summary, ended.ended) == ("open", "Nobody knew the answer.", NOW)


def test_a_new_conversation_ends_the_one_before_but_nobody_elses(memory):
    chat, priyas = start(memory), start(memory, PRIYA)
    email = start(memory, channel="email", now=NOW + 5 * MINUTE)
    ended = replace(chat, ended=NOW + 5 * MINUTE, result="open")
    assert memory.conversations(TOM) == [email, ended] and memory.conversations(PRIYA) == [priyas]
    assert [memory.has_ended(record, NOW + HOUR) for record in (chat, email, priyas)] == [True, False, False]


def test_a_live_conversation_goes_on_while_others_are_replayed(memory):
    live = start(memory)
    for source in ("test", "replay", "history"):
        start(memory, source=source, now=NOW + MINUTE)
    start(memory, now=NOW - 5 * HOUR)  # and one that begins earlier cannot end it either
    assert not memory.has_ended(live, NOW + MINUTE)


def test_a_conversation_is_over_a_day_after_the_last_message(memory):
    record = start(memory)
    record.messages.append(replace(ANSWER, sent=NOW + 3 * HOUR))
    memory.save(record)
    start(memory, PRIYA, now=NOW + 20 * HOUR)  # somebody else goes on writing
    memory.end_silent(NOW + 27 * HOUR - MINUTE)
    assert memory.conversations(TOM) == [record]
    memory.end_silent(NOW + 40 * HOUR)
    ended = replace(record, ended=NOW + 27 * HOUR, result="resolved")
    assert memory.conversations(TOM) == [ended], "it was over then, even if we notice it later"
    memory.end(record, NOW + 50 * HOUR)
    assert memory.conversations(TOM) == [ended], "it only ends once"


@pytest.mark.parametrize("notice", ["has_ended", "end", "start"])
def test_a_silent_conversation_is_over_whoever_notices_it(memory, notice):
    record = start(memory)
    later = NOW + 30 * HOUR
    assert not memory.has_ended(record, NOW + 24 * HOUR - MINUTE)
    if notice == "has_ended":
        assert memory.has_ended(record, NOW + 24 * HOUR)
    elif notice == "end":
        memory.end(record, later)
    else:
        start(memory, now=later)
    assert memory.conversations(TOM)[-1].ended == NOW + 24 * HOUR


# --- times


def test_times_from_another_time_zone_are_understood(memory):
    """9:30 in London is 15:00 in India. As a text, "15:00" would come later than "10:30"."""
    india = timezone(timedelta(hours=5, minutes=30))
    first, second = start(memory, now=NOW.astimezone(india)), start(memory, now=NOW + HOUR)
    assert [record.id for record in memory.conversations(TOM)] == [second.id, first.id]
    second.messages.append(replace(ANSWER, sent=(NOW + HOUR).astimezone(india)))
    memory.save(second)
    assert not memory.has_ended(second, (NOW + 25 * HOUR - MINUTE).astimezone(india))
    assert memory.has_ended(second, (NOW + 25 * HOUR).astimezone(india))


def test_a_day_has_24_hours_even_when_the_clocks_change(memory):
    """In London, noon on 28 March 2027 comes only 23 hours after noon on the day before."""
    london = ZoneInfo("Europe/London")
    record = start(memory, now=datetime(2027, 3, 27, 12, tzinfo=london))
    assert not memory.has_ended(record, datetime(2027, 3, 28, 12, 59, tzinfo=london))
    assert memory.has_ended(record, datetime(2027, 3, 28, 13, tzinfo=london))


def test_a_time_without_a_time_zone_is_refused(memory):
    with pytest.raises(ValueError, match="time zone"):
        start(memory, now=datetime(2026, 12, 31, 9, 30))


# --- the file


def test_opening_the_memory_again_keeps_everything(memory, file):
    record = filled(start(memory))
    memory.save(record)
    again = Memory(file)
    assert again.conversations(TOM) == [record]
    assert start(again).id == "V-02"


@pytest.mark.parametrize("version", [0, VERSION + 1])
def test_a_file_with_other_tables_is_refused_and_left_alone(file, version):
    file.parent.mkdir()
    with closing(sqlite3.connect(file)) as db, db:
        db.execute("CREATE TABLE tickets (id TEXT PRIMARY KEY)")
        db.execute(f"PRAGMA user_version = {version}")
    before = file.read_bytes()
    with pytest.raises(RuntimeError, match="another version of this project"):
        Memory(file)
    assert file.read_bytes() == before


def test_whoever_changes_the_tables_also_raises_the_version():
    """Then come back here and put in the new pair. It keeps an old file from being used as if it were new."""
    assert (VERSION, hashlib.sha256(TABLES.encode()).hexdigest()[:8]) == (1, "71cfc790")


@pytest.mark.parametrize(("channel", "source"), [("fax", "live"), ("chat", "other")])
def test_the_tables_refuse_words_that_we_do_not_know(memory, file, channel, source):
    with pytest.raises(sqlite3.IntegrityError):
        start(memory, channel=channel, source=source)
    with closing(sqlite3.connect(file)) as db:
        assert db.execute("SELECT count(*) FROM conversations").fetchone() == (0,)


def test_the_page_about_the_memory_names_every_table_source_and_result(memory, file):
    page = (ROOT / "docs" / "memory.md").read_text(encoding="utf-8")
    with closing(sqlite3.connect(file)) as db:
        tables = db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
        assert {name for (name,) in tables} == set(table(page, "Table"))
    assert (set(table(page, "Source")), list(table(page, "Result"))) == (set(get_args(Source)), list(get_args(Result)))

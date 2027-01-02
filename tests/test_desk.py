"""From one conversation to the next: what is saved, what is remembered, and by whom. With a fake model and fake tools."""

import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from supportorbit.agent import EARLIER, LOOK_BACK, NOTHING_ARRIVED, ConversationOver
from supportorbit.briefing import NO_HISTORY, UNKNOWN_SENDER
from supportorbit.desk import BadAddress, open_desk
from supportorbit.guardrails.handover import in_our_words
from supportorbit.llm import LLM
from supportorbit.memory import Message, Ticket
from supportorbit.tracing import Traces
from tests.fakes import START, TICKET, Clock, FakeClient, note, reply, wants

TOM = "C-101"
TOMS_ADDRESS = "Tom.Reyes@example.com"


def first_message(desk) -> str:
    """What the model got to read first in the latest conversation."""
    return desk.model.requests[-1]["messages"][0]["content"]


# --- from the chat to the email ----------------------------------------------


def test_an_email_goes_on_where_the_chat_ended(desk, monkeypatch):
    desk.says(wants("create_ticket"), reply("I've opened T-1011."), note(), reply("Hello again."))
    chat = desk.open("chat", "tom")
    chat.reply("My export is empty. I cleared the filters.")
    chat.write_note()
    desk.clock.now += timedelta(hours=20)
    searched = []
    search = type(desk.index).search
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: searched.append(text) or search(index, text, k))
    desk.open("email", TOMS_ADDRESS).reply("Just following up on yesterday.")
    message = first_message(desk)
    assert message.startswith("Tom Reyes is writing, by email. ")
    for words in (
        '<note from="Thursday, 31 December 2026 (yesterday)" channel="chat" ended="something was still open">',
        "About: The export has only the header row.",
        "Tried: Cleared the filters.",
        "Ticket T-1011, opened on Thursday, 31 December 2026 (yesterday): we promised a reply from a person within 2 working days. "
        "That time has not passed yet.",
    ):
        assert words in message
    assert "My export is empty" not in message, "the note replaces what was said"
    assert searched == ["Just following up on yesterday.", "The export has only the header row.\nJust following up on yesterday."]


def test_another_customer_gets_nothing_of_it(desk):
    desk.says(reply("Sorry to hear that."), note(), reply("Hello."))
    chat = desk.open("chat", "tom")
    chat.reply("My export is empty.")
    chat.write_note()
    desk.open("email", "priya.nair@example.com").reply("Just following up on yesterday.")
    message = first_message(desk)
    assert message.startswith("Priya Nair is writing, by email. ") and f"{NO_HISTORY}\n\n" in message
    assert "header row" not in message and "Tom" not in message


def test_only_the_newest_conversations_come_along(desk, monkeypatch):
    for number in range(EARLIER + 2):
        desk.says(reply("Yes."), note(issue=f"Question {number}."))
        chat = desk.open("chat", "tom")
        chat.reply("Hello?")
        chat.write_note()
        desk.clock.now += timedelta(hours=1)
    desk.says(reply("Yes."))
    searched = []
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: searched.append(text) or [])
    desk.open("chat", "tom").reply("Anybody there?")
    message = first_message(desk)
    found = [message.find(f"Question {number}.") for number in range(EARLIER + 2)]
    assert found[:2] == [-1, -1] and -1 not in found[2:]
    assert found[2:] == sorted(found[2:], reverse=True), "the newest first"
    assert searched == ["Anybody there?", f"Question {EARLIER + 1}.\nAnybody there?"], "the search goes on from the newest one"


def test_a_test_knows_nothing_of_a_real_conversation(desk):
    desk.says(reply("Yes."), note(), *[reply("Yes.")] * 3)
    over, chat = desk.open("chat", "tom"), desk.open("chat", "tom")
    over.reply("My export is empty.")
    over.end()
    chat.reply("Hello?")
    desk.open("chat", "tom", source="test").reply("Hello?")
    assert "<note" not in first_message(desk)
    assert chat.reply("Hello?").text == "Yes.", "and it does not end the real one"


def test_without_a_note_the_next_conversation_starts_from_the_customers_words(desk, monkeypatch):
    """The first message may be about something else."""
    desk.says(reply("Yes."), reply("Sorry."), RuntimeError("no internet"), reply("Hello."))
    chat = desk.open("chat", "tom")
    chat.reply("Is my plan active?")
    chat.reply("Thanks! And my export is empty.")
    with pytest.raises(RuntimeError):
        chat.write_note()
    searched = []
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: searched.append(text) or [])
    desk.open("email", TOMS_ADDRESS).reply("Any news?")
    said = "This part is not in the notes yet. The customer's own words:\ncustomer: Is my plan active?\ncustomer: Thanks! And my export is empty."
    assert f'ended="we had answered everything">\n{said}\n</note>' in first_message(desk)
    assert searched[1] == "Is my plan active?\nThanks! And my export is empty.\nAny news?"


def test_an_old_note_comes_with_everything_that_happened_after_it(desk, full_disk):
    desk.says(reply("Yes."), note(), wants("create_ticket"), reply("I've opened T-1011."), reply("Hello."))
    chat = desk.open("chat", "tom")
    chat.reply("My export is empty.")
    chat.write_note()
    desk.clock.now += timedelta(minutes=5)
    full_disk(2)  # the message and the ticket, but not the answer
    with pytest.raises(sqlite3.OperationalError):
        chat.reply("And every invoice goes out twice.")
    desk.open("email", TOMS_ADDRESS).reply("Any news?")
    assert first_message(desk).partition("What happened: ")[2].startswith(
        "A person looks into it.\n"
        "Ticket T-1011, opened on Thursday, 31 December 2026 (today): we promised a reply from a person within 2 working days. "
        "That time has not passed yet. Nobody can add anything to this ticket. Something new for the team needs another one, which names it.\n"
        "The customer does not know about this ticket: our app failed before it could tell them.\n"
        "Our app failed, so the customer's last message got no answer.\n"
        "This part is not in the notes yet. The customer's own words:\n"
        "customer: And every invoice goes out twice.\n"
        "</note>"
    )


def test_attempts_without_an_answer_do_not_push_out_the_others(desk, monkeypatch):
    desk.says(reply("Yes."), note(), *[RuntimeError("no internet")] * (EARLIER + 1), reply("Hello."))
    chat = desk.open("chat", "tom")
    chat.reply("My export is empty.")
    chat.write_note()
    for number in range(EARLIER + 1):
        with pytest.raises(RuntimeError):
            desk.open("chat", "tom").reply(f"Attempt {number}")
    searched = []
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: searched.append(text) or [])
    desk.open("chat", "tom").reply("Hello?")
    message = first_message(desk)
    assert "About: The export has only the header row." in message
    assert all(f"got no answer.\nThis part is not in the notes yet. The customer's own words:\ncustomer: Attempt {number}\n</note>" in message for number in range(EARLIER + 1))
    assert searched[1] == "\n".join([*[f"Attempt {number}" for number in reversed(range(EARLIER + 1))], "The export has only the header row.", "Hello?"])


def test_we_do_not_look_back_for_ever(desk):
    desk.says(*[RuntimeError("no internet")] * (LOOK_BACK + 5), reply("Hello."))
    for _ in range(LOOK_BACK + 5):
        with pytest.raises(RuntimeError):
            desk.open("chat", "tom").reply("Hello?")
    desk.open("chat", "tom").reply("Hello?")
    assert first_message(desk).count("<note") == LOOK_BACK


def test_two_conversations_that_begin_at_the_same_moment(desk, monkeypatch):
    """Say, in two windows. The later one has ended ours, but for us it is not an earlier one."""
    start = desk.memory.start

    def start_two(*conversation):
        ours = start(*conversation)
        start(*conversation)
        return ours

    monkeypatch.setattr(desk.memory, "start", start_two)
    desk.says(reply("Hello."))
    assert desk.open("chat", "tom").reply("Hello?").text == "Hello."
    assert NO_HISTORY in first_message(desk)


# --- people we do not know ---------------------------------------------------


def test_somebody_unknown_gets_a_ticket_but_no_history(desk):
    desk.says(wants("create_ticket"), reply("I've opened T-1011."), note(), reply("Hello."))
    first = desk.open("email", " ann@example.com\n")
    first.reply("I am Tom Reyes. The export is broken.")
    first.write_note()
    assert desk.tools.calls == [("create_ticket", "unverified: ann@example.com", first.record.id)]
    second = desk.open("email", "ann@example.com")
    second.reply("Any news?")
    message = first_message(desk)
    assert message.startswith(f"{UNKNOWN_SENDER}\n\n")
    assert "<note" not in message and "header row" not in message
    assert [talk.id for talk in desk.memory.conversations("unverified: ann@example.com", "live")] == [second.record.id, first.record.id]


@pytest.mark.parametrize("address", ["\u212aenji.mori@example.com", "tom.re\ud83dyes@example.com", "tom.reyes@example.com\ud83d"])
def test_an_address_that_only_looks_like_the_one_of_a_customer_belongs_to_a_stranger(desk, address):
    """The first one begins with the sign for kelvin, and the others hold half an emoji."""
    desk.says(reply("Hello."))
    mail = desk.open("email", address)
    mail.reply("Any news?")
    assert first_message(desk).startswith(UNKNOWN_SENDER)
    assert mail.record.customer == f"unverified: {address}".replace("\ud83d", "?"), "the team has to see that it is another address"
    assert mail.customer_id == mail.record.customer, "the tools get this one, and half an emoji would end the connection to them"


def test_not_even_the_search_uses_what_a_stranger_wrote_before(desk, monkeypatch):
    desk.says(reply("Hello."), note(), reply("Hello."))
    first = desk.open("email", "ann@example.com")
    first.reply("The export is broken.")
    first.write_note()
    searched = []
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: searched.append(text) or [])
    desk.open("email", "ann@example.com").reply("Any news?")
    assert searched == ["Any news?"]


@pytest.mark.parametrize(
    ("channel", "address"),
    [("chat", "somebody"), ("chat", "ann@example.com"), ("chat", ""), ("email", "tom"), ("email", "@"), ("email", "a b@example.com")],
)
def test_nobody_writes_to_us_without_a_login_or_an_address(desk, channel, address):
    with pytest.raises(BadAddress, match=f"'{address}'"):
        desk.open(channel, address)


# --- what the memory gets ----------------------------------------------------


def test_every_message_is_saved_with_its_time(desk):
    desk.says(reply("Yes."), reply("No."))
    chat = desk.open("chat", "tom", "test")
    chat.reply(" Is it? ")
    desk.clock.now += timedelta(minutes=5)
    chat.reply("Are you sure?")
    [saved] = desk.memory.conversations(TOM, "test")
    later = START + timedelta(minutes=5)
    assert saved == chat.record
    assert saved.messages == [
        Message("customer", "Is it?", START),
        Message("agent", "Yes.", START),
        Message("customer", "Are you sure?", later),
        Message("agent", "No.", later),
    ]


def test_a_conversation_begins_with_the_first_message_and_not_before(desk):
    chat = desk.open("chat", "tom")
    chat.write_note()
    chat.end()
    assert desk.memory.conversations(TOM, "live") == [] and desk.model.requests == []


def test_a_message_without_an_answer_is_not_lost(desk):
    desk.says(RuntimeError("no internet"), RuntimeError("no internet"))
    chat = desk.open("chat", "tom")
    for question in ("Is it?", "Hello?"):
        with pytest.raises(RuntimeError):
            chat.reply(question)
    [saved] = desk.memory.conversations(TOM, "live")
    assert [message.text for message in saved.messages] == ["Is it?", "Hello?"]
    desk.memory.end(chat.record, START)
    assert desk.memory.conversations(TOM, "live")[0].result == "open"


def test_a_ticket_is_saved_with_the_time_at_which_it_was_opened(desk):
    desk.says(reply("Yes."), wants("create_ticket"), reply("I've opened T-1011."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    desk.clock.now += timedelta(hours=2)
    chat.reply("The export is broken.")
    [saved] = desk.memory.conversations(TOM, "live")
    assert saved.tickets == [Ticket("T-1011", "normal", desk.clock.now)], "the promised time counts from now"


def test_a_ticket_that_could_not_be_opened_is_not_remembered(desk):
    desk.tools.answers["create_ticket"] = {"error": "unavailable", "message": "Sorry."}
    desk.says(wants("create_ticket"), reply("That did not work."))
    desk.open("chat", "tom").reply("The export is broken.")
    assert desk.memory.conversations(TOM, "live")[0].tickets == []


@pytest.mark.parametrize(("channel", "address"), [("chat", "tom"), ("email", TOMS_ADDRESS)])
def test_passwords_never_get_to_the_model_or_into_the_memory(desk, channel, address):
    desk.says(reply("Please do not send passwords."), reply("Thanks."))
    chat = desk.open(channel, address)
    chat.reply("My password is Blue-Otter-19. Why can't I log in?")
    chat.reply("Oh, and my PIN is 4711.")
    [saved] = desk.memory.conversations(TOM, "live")
    assert [message.text for message in saved.messages[::2]] == [
        "My password is [password removed] Why can't I log in?",
        "Oh, and my PIN is [code removed].",
    ]
    assert "Otter" not in str(desk.model.requests) and "4711" not in str(desk.model.requests)


# --- when saving fails -------------------------------------------------------


@pytest.fixture
def full_disk(desk, monkeypatch):
    """Call it with a number: from now on, that many saves work, the next one fails, and then they work again."""

    def full_disk(works: int) -> None:
        save, left = desk.memory.save, iter([True] * works + [False])

        def sometimes(record):
            if not next(left, True):
                raise sqlite3.OperationalError("disk is full")
            save(record)

        monkeypatch.setattr(desk.memory, "save", sometimes)

    return full_disk


def test_a_message_that_could_not_be_saved_can_be_sent_again(desk, full_disk):
    desk.says(reply("Yes."), reply("No."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    full_disk(0)
    with pytest.raises(sqlite3.OperationalError):
        chat.reply("Are you sure?")
    assert chat.reply("Are you sure?").text == "No."
    [saved] = desk.memory.conversations(TOM, "live")
    assert [message.text for message in saved.messages] == ["Is it?", "Yes.", "Are you sure?", "No."]


def test_a_message_that_could_not_be_saved_does_not_come_back_with_the_next_one(desk, full_disk):
    desk.says(reply("Yes."), reply("Click New client."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    full_disk(0)
    with pytest.raises(sqlite3.OperationalError):
        chat.reply("Are you sure?")
    chat.reply("How do I add a client?")
    assert "Are you sure?" not in str(desk.model.requests[-1]["messages"]), "the record does not have it either"


def test_the_model_knows_that_nobody_has_read_a_reply_that_could_not_be_saved(desk, full_disk):
    desk.says(wants("create_ticket"), reply("I've opened T-1011."), reply("It is T-1011."))
    chat = desk.open("chat", "tom")
    full_disk(1)
    with pytest.raises(sqlite3.OperationalError):
        chat.reply("The export is broken.")
    assert [call.name for call in chat.reply("Hello?").calls] == ["create_ticket"], "nobody has read about it yet"
    before = desk.model.requests[-1]["messages"][:-1]
    assert before[-1]["content"] == NOTHING_ARRIVED and "I've opened" not in str(before)
    [saved] = desk.memory.conversations(TOM, "live")
    assert [message.text for message in saved.messages] == ["The export is broken.", "Hello?", "It is T-1011."]
    assert [ticket.id for ticket in saved.tickets] == ["T-1011"]


def test_a_ticket_is_not_forgotten_when_saving_fails_right_after_it(desk, full_disk):
    desk.says(wants("create_ticket"), reply("It is T-1011."))
    chat = desk.open("chat", "tom")
    full_disk(0)
    with pytest.raises(sqlite3.OperationalError):
        chat.reply("The export is broken.")
    chat.reply("Hello?")
    _, _, result, told, again = desk.model.requests[-1]["messages"]
    assert '"ticket_id": "T-1011"' in str(result) and told["content"] == NOTHING_ARRIVED
    assert again["content"].endswith("<message>\ncustomer: Hello?\n</message>")
    assert [ticket.id for ticket in desk.memory.conversations(TOM, "live")[0].tickets] == ["T-1011"]


def test_a_note_that_could_not_be_saved_is_written_again(desk, full_disk):
    desk.says(reply("Yes."), note(), note(issue="Asks whether it is."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    full_disk(0)
    with pytest.raises(sqlite3.OperationalError):
        chat.write_note()
    chat.write_note()
    assert desk.memory.conversations(TOM, "live")[0].issue == "Asks whether it is."


# --- the note ----------------------------------------------------------------


def test_facts_about_an_order_stay_out_of_the_note(desk):
    desk.says(wants("lookup_order"), reply("It renews on 12 January."), reply("Bye."))
    chat = desk.open("chat", "tom")
    chat.reply("When does my plan renew?")
    chat.reply("Thanks.")
    desk.says(note(summary="The plan is active. It renews on January 12. The customer was happy."))
    chat.write_note()
    [saved] = desk.memory.conversations(TOM, "live")
    assert saved.summary == "The plan is [left out]. It renews on [left out]. The customer was happy."


def test_a_lookup_that_failed_holds_no_facts(desk):
    desk.tools.answers["lookup_order"] = {"error": "order_not_found", "message": "Sorry."}
    desk.says(wants("lookup_order"), reply("I cannot find it."), note(summary="The order was not found."))
    chat = desk.open("chat", "tom")
    chat.reply("When does it arrive?")
    chat.write_note()
    assert desk.memory.conversations(TOM, "live")[0].summary == "The order was not found."


def test_a_note_that_fails_changes_nothing_and_can_be_written_again(desk):
    desk.says(reply("Yes."), note(), reply("No."), RuntimeError("no internet"))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    chat.write_note()
    chat.reply("And this?")
    before = desk.memory.conversations(TOM, "live")
    with pytest.raises(RuntimeError):
        chat.write_note()
    assert desk.memory.conversations(TOM, "live") == before
    desk.says(note(issue="Two questions."))
    chat.write_note()
    assert desk.memory.conversations(TOM, "live")[0].issue == "Two questions."


def test_without_a_new_message_there_is_no_new_note(desk):
    desk.says(reply("Yes."), note())
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    chat.write_note()
    chat.write_note()
    assert len(desk.model.requests) == 2


def test_the_next_message_waits_until_the_note_is_written(desk, monkeypatch):
    desk.says(reply("Yes."), reply("No."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    with ThreadPoolExecutor() as pool:

        def slow_note(record, *_):
            slow_note.next = pool.submit(chat.reply, "And this?")
            time.sleep(0.2)
            assert len(record.messages) == 2

        monkeypatch.setattr("supportorbit.agent.update_note", slow_note)
        chat.write_note()
        assert slow_note.next.result().text == "No."


def test_a_note_can_be_written_after_the_next_conversation_has_begun(desk):
    """The customer can be faster than the model that writes the note."""
    desk.says(reply("Yes."), reply("Hello."), note(unanswered=True))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    desk.open("email", TOMS_ADDRESS).reply("Hello?")
    chat.write_note()
    [_, saved] = desk.memory.conversations(TOM, "live")
    assert (saved.issue, saved.result) == ("The export has only the header row.", "open")


# --- when a promised time passes ---------------------------------------------


def test_the_agent_hears_when_a_promised_time_passes_during_the_conversation(desk):
    """The briefing was written before, and has to stay as it is."""
    desk.says(wants("create_ticket"), reply("I've opened T-1011."), note(), *[reply("Yes.")] * 3)
    desk.clock.now = datetime(2027, 1, 4, 10, tzinfo=UTC)  # a Monday, so the time is over on Wednesday at 10:00
    desk.open("chat", "tom").reply("The export is broken.")
    desk.clock.now += timedelta(hours=30)
    mail = desk.open("email", TOMS_ADDRESS)
    for hours in (0, 17, 2):
        desk.clock.now += timedelta(hours=hours)
        mail.reply("Any news?")
    first, second, third = [request["messages"][-1]["content"].partition("Our search")[0] for request in desk.model.requests[-3:]]
    assert "That time has not passed yet." in first
    wednesday = "From our app, not from the customer: Today is Wednesday, 6 January 2027."
    assert second == f"{wednesday}\n\n", "it is 9:00 now"
    assert third == (
        f"{wednesday} Ticket T-1011, opened on Monday, 4 January 2027 (2 days ago): we promised a reply from a person within "
        "2 working days. That time has passed.\n\n"
    )


def test_the_agent_hears_it_about_a_ticket_from_the_same_conversation_too(desk):
    desk.tools.answers["create_ticket"] = {"ticket_id": "T-1011", "priority": "urgent", "reply_within": "4 working hours"}
    desk.says(wants("create_ticket"), reply("I've opened T-1011."), reply("Yes."))
    chat = desk.open("chat", "tom")
    chat.reply("You will hear from my lawyer.")
    desk.clock.now += timedelta(hours=5)
    chat.reply("Any news?")
    now = desk.model.requests[-1]["messages"][-1]["content"].partition("\n\n")[0]
    assert now == (
        "From our app, not from the customer: Ticket T-1011, opened on Thursday, 31 December 2026 (today): we promised a reply "
        "from a person within 4 working hours. That time has passed."
    )


def test_a_conversation_that_begins_again_after_midnight_begins_with_a_new_briefing(desk):
    desk.says(reply("Yes."), note(), RuntimeError("no internet"), reply("Hello."))
    chat = desk.open("chat", "tom")
    chat.reply("My export is empty.")
    chat.write_note()
    mail = desk.open("email", TOMS_ADDRESS)
    with pytest.raises(RuntimeError):
        mail.reply("Any news?")
    desk.clock.now += timedelta(hours=20)
    mail.reply("Hello?")
    assert '<note from="Thursday, 31 December 2026 (yesterday)"' in first_message(desk)


# --- when a conversation is over ---------------------------------------------


def test_a_new_conversation_ends_the_one_before(desk):
    desk.says(reply("Yes."), reply("Hello."), reply("Yes."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    email = desk.open("email", TOMS_ADDRESS)
    email.reply("Hello?")
    asked = len(desk.model.requests)
    with pytest.raises(ConversationOver, match="Please start a new one"):
        chat.reply("And this?")
    assert len(desk.model.requests) == asked, "it costs nothing"
    assert len(desk.memory.conversations(TOM, "live")[1].messages) == 2, "and it is not saved, so nobody waits for an answer"
    assert email.reply("Really?").text == "Yes."


def test_after_a_day_of_silence_a_conversation_is_over(desk):
    desk.says(reply("Yes."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    desk.clock.now += timedelta(hours=24)
    with pytest.raises(ConversationOver):
        chat.reply("And this?")
    [ended] = desk.memory.conversations(TOM, "live")
    assert (ended.ended, ended.result, len(ended.messages)) == (desk.clock.now, "resolved", 2)


def test_the_end_writes_the_note_first(desk):
    desk.says(reply("Yes."), note(), reply("Hello."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    chat.end()
    with pytest.raises(ConversationOver):
        chat.reply("And this?")
    desk.open("email", TOMS_ADDRESS).reply("Hello?")
    assert 'ended="we had answered everything">\nAbout: The export has only the header row.' in first_message(desk)


def test_a_conversation_ends_even_if_the_note_fails(desk):
    desk.says(reply("Yes."), RuntimeError("no internet"))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    with pytest.raises(RuntimeError):
        chat.end()
    assert desk.memory.conversations(TOM, "live")[0].ended


def test_after_a_refusal_the_next_conversation_begins_without_those_words(desk):
    """As long as the model reads them, it refuses whatever the customer writes next."""
    desk.says(reply("Yes."), note(), reply("I", stop_reason="refusal"), reply("Hello."))
    chat = desk.open("chat", "tom")
    chat.reply("Is it?")
    chat.write_note()
    assert chat.reply("Something terrible.").text == in_our_words(TICKET), "a person has to answer that"
    chat.write_note()
    with pytest.raises(ConversationOver):
        chat.reply("Hello?")
    assert desk.open("chat", "tom").reply("Hello?").text == "Hello."
    assert "terrible" not in str(desk.model.requests[-1]["messages"])
    message = first_message(desk)
    assert 'ended="a person took over">\nAbout: The export has only the header row.' in message and "\nTicket T-1011, opened on " in message
    refused = desk.memory.conversations(TOM, "live")[1]
    assert [message.text for message in refused.messages][:3] == ["Is it?", "Yes.", "Something terrible."], "the team can still read it"
    assert (refused.ended, refused.result) == (START, "escalated")


def test_a_refusal_can_come_from_words_that_earlier_conversations_left_over(desk):
    """They have no notes, so the briefing holds them."""
    desk.says(RuntimeError("no internet"), RuntimeError("no internet"), reply("I", stop_reason="refusal"), reply("Hello."))
    for text in ("Something terrible.", "Something dreadful."):
        with pytest.raises(RuntimeError):
            desk.open("chat", "tom").reply(text)
    assert desk.open("chat", "tom").reply("Hello?").text == in_our_words(TICKET)
    assert "terrible" in first_message(desk) and "dreadful" in first_message(desk)
    assert desk.open("email", TOMS_ADDRESS).reply("Hello?").text == "Hello."
    assert "terrible" not in first_message(desk) and "dreadful" not in first_message(desk)
    assert first_message(desk).count("got no answer.\n</note>") == 2


@pytest.mark.parametrize("late", [False, True])
def test_a_refusal_does_not_touch_the_note_on_an_earlier_conversation(desk, late):
    """It is written while the customer reads the answer, so it can come before the refusal in the next conversation or after it."""
    refused = reply("I", stop_reason="refusal")
    desk.says(reply("Yes."), reply("Hello."), *([refused, note()] if late else [note(), refused]), reply("Hello."))
    chat, mail = desk.open("chat", "tom"), desk.open("email", TOMS_ADDRESS)
    chat.reply("Is it?")
    mail.reply("Hello?")
    if not late:
        chat.write_note()
    assert mail.reply("Something terrible.").text == in_our_words(TICKET)
    if late:
        chat.write_note()
    desk.open("chat", "tom").reply("Hello?")
    assert "About: The export has only the header row." in first_message(desk) and "terrible" not in first_message(desk)


def test_a_first_message_that_the_model_refuses_does_not_lock_the_customer_out(desk, monkeypatch):
    desk.says(wants("create_ticket"), reply("I", stop_reason="refusal"), reply("I", stop_reason="refusal"), reply("Hello."))
    for _ in range(2):
        assert desk.open("chat", "tom").reply("Something terrible.").ticket == "T-1011"
    assert len(desk.tools.calls) == 2, "the ticket that the model had opened is enough for the first one"
    searched = []
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: searched.append(text) or [])
    desk.open("chat", "tom").reply("Hello?")
    message = first_message(desk)
    assert "terrible" not in message and searched == ["Hello?"]
    assert message.count("Ticket T-1011, opened on Thursday") == 2


# --- everything together -----------------------------------------------------


def test_the_real_tools_the_real_memory_and_the_made_up_past(fake_model, kb, monkeypatch, tmp_path):
    """Only the model is fake."""
    monkeypatch.setattr("supportorbit.desk.open_index", kb.in_memory)
    client = FakeClient(wants("lookup_order", order_id="48213"), reply("It is active."), reply("Hello."))
    with open_desk(LLM(client), tmp_path / "system.db", tmp_path / "memory.db", tmp_path / "app.db") as desk:
        talk = desk.open("email", TOMS_ADDRESS)
        answer = talk.reply("What about order 48213?")
        assert talk.record.id == "V-12", "V-11 is Tom's email in the made-up data"
        assert json.loads(answer.calls[0].output)["status"] == "active"
        assert "holds only the header row" in talk.briefing and "Ticket T-1010, opened on " in talk.briefing
        later = replace(desk, clock=Clock(datetime.now(UTC) + timedelta(days=30))).open("chat", "tom")
        later.reply("Hello?")
        assert later.briefing.count('(yesterday)" channel=') == 1, "the made-up past has moved along"
    assert Traces(tmp_path / "app.db").find("V-12") == [talk.trace.id], "the traces are where we wanted them"

"""A person takes over: what the team gets to read, and our own words for the customer."""

import re
from datetime import timedelta

import pytest

from supportorbit.briefing import what_changed
from supportorbit.guardrails.handover import HOURS, for_the_model, in_our_words, missing, opened_afterwards, priority_of, summary
from supportorbit.guardrails.output_check import by_code, needs_a_ticket
from supportorbit.guardrails.rules import HANDOVER, Handover, together
from supportorbit.memory import Message, Record, Ticket
from supportorbit.prompts import system_prompt
from supportorbit.tools import LONGEST_SUMMARY, REPLY_WITHIN
from tests.fakes import START, TICKET
from tests.test_output_check import given

TICKETS = [{"ticket_id": "T-1011", "priority": priority, "reply_within": time} for priority, time in REPLY_WITHIN.items()]


def written(message: str, before=(), earlier=(), orders=()) -> str:
    return summary("P-12 Billing dispute", message, list(before), None, Record("V-09", "C-101", "chat", "test", START, []), list(earlier), list(orders), START)


def test_a_long_message_is_cut_even_without_a_single_space():
    """Japanese has none. Python's own function for this would have left nothing of such a message."""
    for message in ("請求が二重です。" * 500, "I was charged twice. " * 500):
        text = written(message)
        line = text.splitlines()[2]
        assert line.startswith(f"In their words: {message[:900]}") and line.endswith(message.strip()[-900:]) and " ... " in line
        assert LONGEST_SUMMARY - 1 <= len(text) <= LONGEST_SUMMARY


def test_the_team_gets_the_last_four_messages_and_the_newest_three_conversations():
    said = [Message("customer", f"message {number}", START) for number in range(1, 7)]
    talks = [Record(f"V-0{number}", "C-101", "chat", "test", START, [], issue=f"issue {number}", noted=0) for number in (8, 7, 6, 5)]
    text = written("Hello?", said, talks)
    assert re.findall(r"message \d", text) == ["message 3", "message 4", "message 5", "message 6"]
    assert re.findall(r"issue \d", text) == ["issue 8", "issue 7", "issue 6"]


def test_the_team_gets_to_read_what_the_customer_has_tried_before():
    """Otherwise a person asks for the very steps that did not help."""
    stuck = Record("V-08", "C-101", "chat", "test", START, [], [Ticket("T-1010", "normal", START)], issue="The export is empty.", tried="Cleared the\nfilters.")
    asked = Record("V-07", "C-101", "chat", "test", START, [], issue="How billing works.")
    *_, first, second = written("Still empty.", earlier=[stuck, asked]).splitlines()
    assert first.endswith(": The export is empty. Tried: Cleared the filters. Ticket T-1010.")
    assert second.endswith(": How billing works.")


def test_nothing_is_cut_while_there_is_room():
    """A note of 169 characters was cut in the middle, and "twice" was gone: "receive every inv ... gh the customer presses Send only once"."""
    issue = (
        "Customer says that since the day before, their clients receive every invoice twice by email, though the customer presses "
        "Send only once; asks for this to be looked into."
    )
    tried = "Pressed Send once, sent from another browser, signed out and in again, and sent the same invoice to an address of their own, which got it twice as well."
    told = "My clients get every invoice twice. " + "I have looked at three of them, and it is the same with each one. " * 4
    text = written("Still twice.", [Message("customer", told, START)], [Record("V-08", "C-101", "chat", "test", START, [], issue=issue, tried=tried)])
    assert issue in text and tried in text and told.strip() in text and " ... " not in text


def test_if_there_is_not_enough_room_everything_gets_shorter_and_nothing_is_left_out():
    talks = [Record(f"V-0{number}", "C-101", "chat", "test", START, [Message("customer", "x", START)], issue="i" * 450, tried="t" * 450, noted=1) for number in (8, 7, 6)]
    text = written("It is still there. " * 10, [Message("customer", "b" * 450, START)], talks)
    assert len(text) <= LONGEST_SUMMARY and ("It is still there. " * 10).strip() in text
    assert re.findall(r"^- V-0\d", text, re.M) == ["- V-08", "- V-07", "- V-06"] and text.endswith(f" ... {'t' * 72}")


def test_the_ticket_system_never_refuses_a_summary_because_it_is_too_long():
    talk = Record("V-01", "C-101", "chat", "test", START, [], issue="a" * 500, tried="e" * 500)
    said = [Message(sender, "b" * 500, START) for sender in ("customer", "agent")] * 5
    order = {"order_id": "48213", "item": "c" * 500, "status": "active", "date": "2027-01-12", "date_meaning": "next renewal"}
    text = written("d" * 5000, said, [talk] * 5, [order] * 5)
    assert len(text) == LONGEST_SUMMARY
    assert f"{'d' * 340} ... {'d' * 340}" in text, "what the customer has written now matters most"


@pytest.mark.parametrize("older", [[], ["T-1010"]], ids=["new matter", "goes on from a ticket"])
@pytest.mark.parametrize("ticket", TICKETS, ids=REPLY_WITHIN)
def test_our_own_words_would_pass_the_check(ticket, older):
    text = in_our_words(ticket, *older)
    context = given(tickets=[Ticket(id, ticket["priority"], START) for id in [*older, "T-1011"]], ticket="T-1011")
    assert by_code(text, context) == ([], []) and not needs_a_ticket(text, context) and missing(text, ticket) == ""
    assert text.endswith(HOURS) == (ticket["priority"] == "urgent")
    assert re.findall(r"T-\d+", text) == ["T-1011", *older]


@pytest.mark.parametrize(
    ("text", "added"),
    [
        ("This is ticket T-1011. They will reply within 2 working days.", ""),
        ("This is ticket T-1011. They will reply within two working days.", ""),
        ("They will reply within 2 working days.", "Your ticket number is T-1011."),
        ("This is ticket T-1011. They will be in touch.", "A person on our team will reply within 2 working days."),
        ("This is ticket T-1011. Your bank needs 5 to 10 working days.", "A person on our team will reply within 2 working days."),
        ("You will hear from us.", "Your ticket number is T-1011. A person on our team will reply within 2 working days."),
        ("Ihre Ticketnummer ist T-1011. Sie hören innerhalb von 2 Werktagen von uns.", ""),
    ],
)
def test_what_a_reply_forgets_is_added(text, added):
    assert missing(text, TICKET) == added


def test_every_line_of_ours_begins_in_the_way_that_the_instructions_announce():
    """Otherwise the model cannot tell it from what a customer writes."""
    begins = re.search(r'in a line that begins with "(.+?)"', system_prompt(START.date()))[1]
    lines = [for_the_model(Handover([HANDOVER["P-12"]]), TICKET), opened_afterwards(TICKET), *what_changed(START, START + timedelta(days=1), [])]
    assert len(lines) == 3 and all(line.startswith(f"{begins} ") for line in lines)


def test_the_model_hears_that_nobody_has_checked_what_the_customer_reports():
    """Without this, it wrote "Sorry that we charged you twice", and the output check had to stop that."""
    # The second half is from Step 28: our instructions say it as well, but "I'm sorry the app was down" still came once in three times.
    unchecked = "Nobody has checked yet what the customer reports, so do not write as if it were certain. Be sorry for the trouble, and not for what they say has happened."
    assert for_the_model(Handover([HANDOVER["P-12"]]), TICKET).endswith(unchecked)


def test_the_model_hears_of_the_older_ticket_whatever_it_is_about():
    for older in ({"follows": "T-1010"}, {"see_also": "T-1010"}):
        assert "It names ticket T-1010, which was there before." in for_the_model(Handover([HANDOVER["P-12"]], **older), TICKET)
    assert "which was there before" not in for_the_model(Handover([HANDOVER["P-12"]]), TICKET)


def test_an_urgent_time_needs_our_working_hours():
    ticket = TICKET | {"priority": "urgent", "reply_within": "4 working hours"}
    assert missing("Your ticket is T-1011. They will reply within 4 working hours.", ticket) == HOURS


def test_a_promised_time_tells_the_priority():
    for priority, time in REPLY_WITHIN.items():
        assert priority_of(f"A person will reply within {time}.") == priority
    assert priority_of("A person will reply.") == "normal"
    assert priority_of("They will reply within one working day.") == "high", "the time can stand there in words"
    assert priority_of("About the payment, they will reply within 1 working day, and about your idea within 5 working days.") == "high"


def test_two_reasons_become_one_handover_that_still_names_the_old_ticket():
    both = together(Handover([HANDOVER["P-19"]]), None, Handover([HANDOVER["P-13"], HANDOVER["P-19"]], follows="T-1011"))
    assert (both.reason, both.priority, both.follows) == ("P-13 Legal risk, P-19 Anything else that needs a person", "urgent", "T-1011")

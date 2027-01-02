"""What the support lead gets to read: every number with its meaning next to it, and no word that somebody else could have typed."""

import re
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from html import unescape

import pytest

from supportorbit.dashboard import NEWEST, SOURCES, as_html, percent, typical
from supportorbit.memory import Outcome, Ticket
from supportorbit.metrics import Escalation, Numbers, Share

NOW = datetime(2027, 1, 2, 17, 5, tzinfo=UTC)
NOBODY = Numbers(
    since=None,
    chats=0,
    emails=0,
    resolved=Share(0, 0),
    escalated=Share(0, 0),
    open=Share(0, 0),
    until_resolved=[],
    until_handoff=[],
    traced=0,
    tool_calls=Share(0, 0),
    cache=Share(0, 0),
    cost=0,
    running=0,
    escalations=[],
    others=[],
)
ELEVEN = replace(
    NOBODY,
    since=datetime(2026, 12, 30, 8, 15, tzinfo=UTC),
    chats=8,
    emails=3,
    resolved=Share(5, 11),
    escalated=Share(4, 11),
    open=Share(2, 11),
    until_resolved=[timedelta(seconds=number) for number in (4, 12, 300, 8, 20)],
    until_handoff=[timedelta(seconds=number) for number in (2, 3, 5, 90)],
    traced=11,
    tool_calls=Share(9, 10),
    cache=Share(1, 4),
    cost=0.0341,
    running=1,
)


def escalation(number: int = 1, name="Tom Reyes", reason="P-12 Billing dispute", ended=NOW) -> Escalation:
    ticket = Ticket(f"T-{1010 + number}", "high", NOW + timedelta(minutes=number), reason=reason)
    return Escalation(Outcome(f"V-{number}", name, "chat", NOW, ended, "escalated", NOW, [ticket]), ticket)


def tiles(numbers: Numbers) -> dict[str, list[str]]:
    """The name of each number -> the number, of how many, and what it means."""
    html = as_html(numbers, "live", NOW)
    found = [[unescape(part) for part in re.findall(r"<(?:h2|p)[^>]*>(.*?)</(?:h2|p)>", tile)] for tile in re.findall(r"<section>(.*?)</section>", html)]
    return {name: rest for name, *rest in found}


def rows(numbers: Numbers) -> list[list[str]]:
    html = as_html(numbers, "live", NOW)
    return [[unescape(cell) for cell in re.findall(r"<td>(.*?)</td>", row)] for row in re.findall(r"<tr>(.*?)</tr>", html) if "<td>" in row]


def test_each_number_stands_next_to_how_many_it_was_counted_from():
    assert {name: [value, of] for name, (value, of, _) in tiles(ELEVEN).items()} == {
        "Conversations": ["11", "8 by chat, 3 by email"],
        "Resolution rate": ["45%", "5 of 11 conversations"],
        "Escalation rate": ["36%", "4 of 11 conversations"],
        "Tool-call success rate": ["90%", "9 of 10 calls"],
        "Time to resolution": ["12 s", "median of 5 resolved conversations"],
        "Time to handoff": ["4.0 s", "median of 4 escalated conversations"],
        "Cache hit rate": ["25%", "1 of 4 general questions"],
        "Cost per conversation": ["0.31 cents", "3.41 cents for 11 conversations"],
    }


def test_each_number_says_what_it_means():
    meanings = {name: meaning for name, (_, _, meaning) in tiles(ELEVEN).items()}
    assert meanings["Conversations"] == "Since 30 December 2026. 1 more is still going on."
    assert "finished these alone, without a ticket" in meanings["Resolution rate"]
    assert "has not said that it helped, or only asked for news about an older ticket" in meanings["Resolution rate"]
    assert "a person took over" in meanings["Escalation rate"] and "“There is no such order” is an answer as well" in meanings["Tool-call success rate"]
    assert "first message to the assistant's last answer" in meanings["Time to resolution"]
    assert "first message to the ticket for the person" in meanings["Time to handoff"]
    assert "for the answers, for our checks, and for the notes" in meanings["Cost per conversation"]
    assert all(len(meaning) > 20 for meaning in meanings.values())


def test_why_the_two_rates_do_not_make_100_percent_together():
    why = "2 conversations ended open: no person took over, but the assistant opened a ticket, or a question was left without an answer."
    assert why in as_html(ELEVEN, "live", NOW)
    assert "ended open" not in as_html(replace(ELEVEN, open=Share(0, 11)), "live", NOW)


def test_as_long_as_there_is_nothing_to_count_no_number_is_made_up():
    shown = tiles(NOBODY)
    assert {name: value for name, (value, *_) in shown.items()} == {"Conversations": "0"} | dict.fromkeys(list(shown)[1:], "–")
    assert "No person has had to take over yet." in as_html(NOBODY, "live", NOW)


@pytest.mark.parametrize(("part", "whole", "shown"), [(0, 3, "0%"), (1, 3, "33%"), (2, 3, "67%"), (3, 3, "100%"), (249, 250, "99%"), (1, 250, "1%")])
def test_all_and_nothing_are_only_said_if_it_is_true(part, whole, shown):
    assert percent(Share(part, whole)) == shown


@pytest.mark.parametrize(
    ("seconds", "shown"),
    [([2.64], "2.6 s"), ([0.04], "0.0 s"), ([10.4], "10 s"), ([59.4], "59 s"), ([59.6], "1 min 0 s"), ([185], "3 min 5 s"), ([7800], "2 h 10 min"), ([1, 2, 900], "2.0 s"), ([20, 41], "30 s")],
)
def test_the_typical_time_is_the_one_in_the_middle(seconds, shown):
    assert typical([timedelta(seconds=number) for number in seconds]) == shown


def test_conversations_without_a_trace_are_named_and_nobody_says_that_they_were_free():
    left_out = "4 conversations left no trace, and only the traces know about the tool calls, the cache and the costs."
    seven = replace(ELEVEN, traced=7)
    assert left_out in as_html(seven, "live", NOW)
    assert tiles(seven)["Cost per conversation"][:2] == ["0.49 cents", "3.41 cents for 7 conversations"]
    assert "no trace" not in as_html(ELEVEN, "live", NOW)


def test_an_escalation_says_when_who_why_and_which_ticket():
    numbers = replace(ELEVEN, escalations=[escalation(2), escalation(1, name="", ended=None)])
    assert rows(numbers) == [
        ["2 Jan 2027, 17:07", "Tom Reyes", "P-12 Billing dispute", "high", "T-1012", "V-2, chat"],
        ["2 Jan 2027, 17:06", "Unknown address", "P-12 Billing dispute", "high", "T-1011", "V-1, chat, still going on"],
    ]


def test_only_the_newest_escalations_are_shown_and_the_list_says_how_many_there_are():
    many = [escalation(number) for number in range(NEWEST + 4, 0, -1)]
    shown = rows(replace(ELEVEN, escalations=many))
    assert [row[4] for row in shown] == [one.ticket.id for one in many[:NEWEST]]
    assert f"The newest {NEWEST} of {NEWEST + 4}." in as_html(replace(ELEVEN, escalations=many), "live", NOW)


def test_a_ticket_that_is_not_in_the_list_is_named_below_it():
    def below(number: int) -> str:
        tickets = [Ticket(f"T-{1000 + one}", "normal", NOW) for one in range(number, 0, -1)]
        return as_html(replace(ELEVEN, escalations=[escalation()], others=tickets), "live", NOW).rpartition("</table>")[2]

    assert "stayed in charge" not in below(0)
    assert "opened 1 ticket for our team and stayed in charge: T-1001." in below(1)
    assert "opened 12 tickets for our team and stayed in charge: T-1012, T-1011, " in below(12) and "T-1003, and 2 older." in below(12)


def test_a_word_can_never_become_a_part_of_the_page():
    """All of these words are ours, as far as we know today."""
    html = as_html(replace(ELEVEN, escalations=[escalation(name="<b>Tom</b>", reason='<img src="x">')]), "live", NOW)
    assert "<b>" not in html and "<img" not in html and "&lt;b&gt;Tom&lt;/b&gt;" in html


@pytest.mark.parametrize("source", SOURCES)
def test_the_page_says_what_kind_of_conversations_it_shows_and_when_it_counted(source):
    html = unescape(as_html(ELEVEN, source, NOW))
    assert SOURCES[source][1] in html and "Counted on 2 January 2027 at 17:05 UTC." in html
    assert "Only conversations that are over count here." in html

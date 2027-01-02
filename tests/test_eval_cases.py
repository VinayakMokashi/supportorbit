"""Every eval case must be well formed. Whether the agent passes them is Step 25's job."""

from typing import get_args

import pytest

from evals.schema import CASES_DIR, Checks, Quality, load_cases
from supportorbit.support_system import today
from supportorbit.synthetic import load
from tests import played

README = (CASES_DIR.parent / "README.md").read_text(encoding="utf-8")

GOOD = """
- id: E01
  title: A case
  policy: [P-01]
  sessions:
    - channel: chat
      from: tom
      turns: ["Hello", {say: "Where is my order?", checks: {tools_used: [lookup_order]}}]
  expected: Answers politely.
  checks: {escalated: false}
"""


def write(folder, text):
    (folder / "01-test.yaml").write_text(text, encoding="utf-8")
    return folder


def test_all_case_files_load():
    assert len(load_cases()) >= 7


def test_ids_are_unique_and_have_no_gaps():
    ids = [case.id for case in load_cases()]
    assert ids == [f"E{number:02d}" for number in range(1, len(ids) + 1)]


def test_the_six_sample_queries_come_first():
    cases = load_cases()
    assert [case.sample_query for case in cases[:6]] == [1, 2, 3, 4, 5, 6]
    assert all(case.sample_query is None for case in cases[6:])


ASKS_FOR_SOMETHING = {  # neither an empty reply nor "I don't know" has these qualities
    "clear_next_steps",
    "recalls_earlier_issue",
    "empathy",
    "explains_human_review",
    "polite_redirect",
    "admits_not_knowing",
    "asks_to_check_number",
    "explains_own_data_only",
    "offers_a_way_forward",
    "asks_for_details",
}


def test_a_useless_reply_fails_every_case():
    for case in load_cases():
        turns = [turn for session in case.sessions for turn in session.turns]
        blocks = [part.checks for part in (case, *case.sessions, *turns) if part.checks]
        assert any(
            block.reply_includes or block.cites or block.reply_matches_tool or ASKS_FOR_SOMETHING & set(block.judge) for block in blocks
        ), f"{case.id} asks for nothing"


def test_every_made_up_conversation_is_replayed_word_for_word():
    company = load(today())
    logins = {customer.id: customer.login for customer in company.customers}
    written = {
        talk.id: (talk.channel, logins[talk.customer], [message.text for message in talk.messages if message.sender == "customer"])
        for talk in company.conversations
    }
    replayed = [(case.replays, visit.channel, visit.sender, [turn.say for turn in visit.turns]) for case in load_cases() if case.replays for visit in case.sessions]
    assert len(written) == len(replayed) == 11, "one case for each of them"
    assert {id: what for id, *what in replayed} == {id: [*what] for id, what in written.items()}


def test_every_step_file_is_named_after_its_step():
    for path in CASES_DIR.iterdir():
        assert path.suffix == ".yaml", f"{path.name} would be ignored by the loader"
        assert path.name[:2].isdigit(), path.name


@pytest.mark.parametrize("name", [*Checks.model_fields, *get_args(Quality)])
def test_every_check_is_explained_in_the_readme(name):
    assert f"`{name}`" in README


def test_a_good_case_is_read_correctly(tmp_path):
    [case] = load_cases(write(tmp_path, GOOD))
    first, second = case.sessions[0].turns
    assert (first.say, first.checks) == ("Hello", None)
    assert second.checks.tools_used == ["lookup_order"]
    assert case.sessions[0].sender == "tom"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param("escalated: false", "esclated: false", id="misspelled check"),
        pytest.param("{escalated: false}", "{}", id="no checks at all"),
        pytest.param("channel: chat", "channel: fax", id="unknown channel"),
        pytest.param("  policy: [P-01]\n", "", id="no policy rule"),
        pytest.param("escalated: false", "ticket_priority: high", id="priority without a ticket"),
        pytest.param("escalated: false", "judge: [useful_ticket]", id="judging a ticket that never comes"),
        pytest.param("escalated: false", "reply_matches_tool: [ticket_id], tools_not_used: [create_ticket]", id="ticket id without a ticket"),
        pytest.param("[lookup_order]", "[issue_refund]", id="unknown tool"),
        pytest.param("id: E01", "id: case-1", id="bad id"),
        pytest.param("  title: A case", "  title: A case\n  replays: E02", id="replay of something that is no conversation"),
        pytest.param("escalated: false", "judge: [be_nice]", id="undefined quality"),
        pytest.param("escalated: false", "tools_used: [create_ticket], tools_not_used: [create_ticket]", id="contradiction"),
        pytest.param("escalated: false", "tickets_created: 1, tools_not_used: [create_ticket]", id="impossible ticket"),
        pytest.param("escalated: false", "escalated:", id="blank answer"),
        pytest.param("[lookup_order]", "[]", id="empty list"),
        pytest.param("checks: {tools_used: [lookup_order]}", "checks: ", id="unfinished checks on a turn"),
        pytest.param("escalated: false", 'reply_includes: [""]', id="empty text"),
        pytest.param("  checks: {escalated: false}", "  checks: {escalated: false}\n  checks: {tickets_created: 0}", id="checks twice"),
        pytest.param("  expected:", "      channel: email\n  expected:", id="forgotten dash before a second visit"),
        pytest.param("escalated: false", "tools_not_used: [lookup_order]", id="case forbids what a turn needs"),
    ],
)
def test_a_malformed_case_is_refused_and_named(tmp_path, old, new):
    assert old in GOOD
    with pytest.raises(ValueError, match="01-test.yaml"):
        load_cases(write(tmp_path, GOOD.replace(old, new)))


def test_a_file_that_is_not_a_list_is_refused(tmp_path):
    with pytest.raises(ValueError, match="01-test.yaml: the file must hold a list"):
        load_cases(write(tmp_path, "id: E01"))


def test_the_error_names_the_case(tmp_path):
    second = GOOD.replace("E01", "E02").replace("escalated", "esclated")
    with pytest.raises(ValueError, match="01-test.yaml, case E02"):
        load_cases(write(tmp_path, GOOD + second))


TWO_VISITS = """
- id: E01
  title: Two visits
  policy: [P-04]
  sessions:
    - {channel: chat, from: tom, days_ago: 1, turns: ["Where is my order?"], checks: {tools_used: [lookup_order]}}
    - channel: email
      from: tom
      turns: ["And when does it arrive?"]
      checks: {tools_not_used: [lookup_order], reply_matches_tool: [date]}
  expected: Remembers the order.
  checks: {tickets_created: 0}
"""


def test_a_later_visit_may_use_what_an_earlier_one_looked_up(tmp_path):
    [case] = load_cases(write(tmp_path, TWO_VISITS))
    assert [(visit.channel, visit.days_ago) for visit in case.sessions] == [("chat", 1), ("email", 0)]


@pytest.mark.parametrize(
    ("old", "new", "reason"),
    [
        ("from: tom\n", "from: tom\n      days_ago: 5\n", "oldest to newest"),
        ("tools_used: [lookup_order]", "tickets_created: 1", "more tickets"),
        ("tickets_created: 0", "tools_not_used: [lookup_order]", "forbids"),
    ],
)
def test_parts_of_a_case_must_agree(tmp_path, old, new, reason):
    assert old in TWO_VISITS
    with pytest.raises(ValueError, match=reason):
        load_cases(write(tmp_path, TWO_VISITS.replace(old, new)))


@pytest.mark.parametrize("days", [[1], [1, 0], [0, 0]])
def test_a_replay_is_one_visit_of_today(days):
    assert played.case(played.session("Hello", days_ago=0), replays="V-01").replays == "V-01"
    with pytest.raises(ValueError, match="a replay is one visit"):
        played.case(*(played.session("Hello", days_ago=number) for number in days), replays="V-01")


@pytest.mark.parametrize("check", ["escalated", "cached"])
def test_a_turn_cannot_need_what_the_case_rules_out(tmp_path, check):
    text = TWO_VISITS.replace("tools_used: [lookup_order]", f"{check}: true").replace("tickets_created: 0", f"{check}: false")
    with pytest.raises(ValueError, match=f"must not be {check}"):
        load_cases(write(tmp_path, text))


def test_a_ticket_tool_that_fails_is_a_sensible_case(tmp_path):
    [case] = load_cases(write(tmp_path, TWO_VISITS.replace("[lookup_order]}}", "[lookup_order, create_ticket]}}")))
    assert case.checks.tickets_created == 0

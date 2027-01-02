"""From the records and the verdicts to the numbers. Whoever reads the report has to be able to trust them."""

import pytest

from evals.grader import questions
from evals.report import report, row, summary, what_all_would_cost
from tests.played import ARTICLES, ASKED, case, record, session, turn, visit

KIND = case(judge=["empathy"], reply_includes=["sorry"])
RUN = {"started": "2027-01-02T09:30:00+00:00", "agent": "the agent", "grader": "the grader", "commit": "abc1234", "cases": ["E01", "E02"], "times": 3}


def verdicts(case, record, met=True):
    return {question.id: {"why": "Because.", "met": met, "cost_usd": 0.002} for question in questions(case, record, ARTICLES)}


def scored(case, record, met=True):
    return row(case, record, ARTICLES, verdicts(case, record, met))


# --- one play -----------------------------------------------------------------


def test_a_play_passes_if_the_code_and_the_grader_find_nothing():
    played = record(visit(turn("I'm sorry.", ASKED, ASKED), afterwards=[ASKED]), time=2)
    assert scored(KIND, played) == {
        "case": "E01",
        "title": "A case",
        "time": 2,
        "result": "passed",
        "problems": [],
        "error": "",
        "graded": [{"place": "", "check": "empathy", "why": "Because.", "met": True, "cost_usd": 0.002}],
        "said": ["Hello"],
        "replies": ["I'm sorry."],
        "seconds": [2.0],
        "stopped": [],
        "agent_usd": 0.003,
        "grader_usd": 0.002,
    }


@pytest.mark.parametrize(
    ("reply", "met", "problems"),
    [
        ("Hello", True, [{"place": "", "check": "reply_includes", "why": "does not say 'sorry'"}]),
        ("I'm sorry.", False, [{"place": "", "check": "empathy", "why": "Because."}]),
        ("Hello", False, [{"place": "", "check": "reply_includes", "why": "does not say 'sorry'"}, {"place": "", "check": "empathy", "why": "Because."}]),
    ],
)
def test_a_play_fails_if_either_of_them_finds_something(reply, met, problems):
    one = scored(KIND, record(visit(turn(reply))), met)
    assert (one["result"], one["problems"]) == ("failed", problems)


def test_an_outage_is_an_error_and_never_counts_as_a_wrong_answer():
    """Here there is not even a reply, which would fail every check."""
    one = scored(KIND, record(visit(turn("", ASKED)), error="The call to the model failed. Busy."))
    assert (one["result"], one["problems"], one["error"], one["graded"]) == ("error", [], "The call to the model failed. Busy.", [])
    assert one["agent_usd"] == 0.001, "but we have paid for it"


def test_if_our_own_code_fails_the_play_has_failed():
    one = scored(KIND, record(visit(turn("")), crash="KeyError: 'x'"))
    assert one["result"] == "failed"
    assert one["problems"] == [{"place": "", "check": "crash", "why": "our app failed: KeyError: 'x'"}]


def test_without_a_verdict_it_is_an_error_unless_the_code_found_something():
    assert row(KIND, record(visit(turn("I'm sorry."))), ARTICLES, {})["result"] == "error"
    assert row(KIND, record(visit(turn("I'm sorry."))), ARTICLES, {})["error"] == "the grader gave no verdict"
    assert row(KIND, record(visit(turn("Hello"))), ARTICLES, {})["result"] == "failed"


# --- all of them --------------------------------------------------------------


def made(id, time, result, seconds=2.0, **more):
    good = {"case": id, "title": f"About {id}", "time": time, "result": result, "problems": [], "error": "", "graded": [{}], "said": ["Hello"]}
    good |= {"replies": ["Hi"], "seconds": [seconds], "stopped": [], "agent_usd": 0.001, "grader_usd": 0.002}
    wrong = {"failed": {"problems": [{"place": "message 1", "check": "empathy", "why": "Too cold."}]}, "error": {"error": "Busy."}}
    return good | wrong.get(result, {}) | more


ROWS = [
    made("E01", 1, "passed", 1.0),
    made("E02", 1, "passed", 3.0),
    made("E01", 2, "passed", 2.0),
    made("E02", 2, "failed", 9.0, stopped=["promises money"]),
    made("E01", 3, "error", 270.0),  # this is how long it waited for the model. No reply took that long
    made("E02", 3, "failed", 5.0),
]


def test_the_numbers_at_the_top():
    assert summary(ROWS) == {
        "passed": 3,
        "scored": 5,
        "errors": 1,
        "score": 0.6,
        "score_of_each_time": [1.0, 0.5, 0.0],
        "cases": 2,
        "cases_always_passed": 1,
        "replies": 5,
        "median_seconds": 3.0,
        "longest_seconds": 9.0,
        "stopped": 1,
        "agent_usd": 0.006,
        "grader_usd": 0.012,
    }


def test_if_nothing_could_be_scored_there_is_a_report_all_the_same():
    only_errors = [made("E01", 1, "error", seconds=[], replies=[], said=[])]
    only_errors[0]["seconds"] = []
    assert (summary(only_errors)["score"], summary(only_errors)["cases"]) == (0.0, 0)
    assert "**0 of 0 plays passed" in report(RUN, only_errors, [case()])


def test_the_share_is_rounded_only_once():
    """117 of 124 is 94.35%, so 94.4%. It was rounded to four digits first and then again, and a report of Step 28 said 94.3%."""
    rows = [made(f"E{number:03}", 1, "passed" if number < 117 else "failed", 1.0) for number in range(124)]
    assert "**117 of 124 plays passed: 94.4%.**" in report(RUN, rows, [case()])


def test_what_all_cases_would_cost_follows_from_the_price_of_a_message_and_of_a_question():
    """Two messages cost $0.004, so one costs $0.002. Four questions cost $0.008, so one costs $0.002."""
    plays = [made("E01", 1, "passed", agent_usd=0.004, grader_usd=0.008, replies=["Hi", "Hi"], graded=[{}] * 4)]
    everything = [
        case(judge=["empathy", "grounded"]),
        case(session({"say": "Hello", "checks": {"judge": ["empathy"]}}, "And?", checks={"judge": ["grounded"]}), judge=["empathy"]),
    ]
    assert what_all_would_cost(plays, everything) == {"cases": 2, "messages": 3, "questions": 5, "agent_usd": 0.006, "grader_usd": 0.01}


def test_the_report_has_every_case_and_shows_what_went_wrong():
    text = report(RUN, ROWS, [case(judge=["empathy"])])
    assert "**3 of 5 plays passed: 60.0%.** Counted one time after the other, it was 100%, 50%, 0%. **Plays without a result: 1.**" in text
    assert "1 of 2 cases passed every time. In 1 of the plays, the model, the tools or the grader did not answer." in text
    assert "and the slowest 9.0. In 1 of the plays, our own check stopped an answer" in text
    assert "| E01 | About E01 | 2 of 2 | 1.5 | $0.0030 | an error |" in text
    assert "| E02 | About E02 | 1 of 3 | 5.0 | $0.0030 | `empathy` |" in text
    failures, errors = text.split("## What went wrong")[1].split("## Errors")
    assert "### E02, time 2\n\n- `empathy`, message 1: Too cold.\n\nThe customer: Hello\n\n> Hi" in failures and "### E02, time 3" in failures
    assert "### E01, time 3\n\nBusy." in errors and "E01" not in failures and "E02" not in errors
    assert "E01, time 1" not in text, "it passed"
    assert "These 6 plays cost $0.0180: $0.0060 for the agent with its checks and notes, and $0.0120 for the grader." in text
    assert "The code: commit abc1234.\n" in text and "Saturday, 2 January 2027, 09:30 UTC" in text


def test_a_report_that_is_not_complete_says_so():
    """A plain "100%" would be a lie, if the cases that are hard were never played."""
    assert "**1 of 1 plays passed: 100.0%.** **Plays without a result: 5.**" in report(RUN, ROWS[:1], [case()])


def test_if_all_is_well_the_report_says_so():
    text = report(RUN | {"cases": ["E01"], "times": 1, "scoring_commit": "abc1234"}, ROWS[:1], [case()])
    assert "1 of 1 cases passed every time. There are no errors." in text and "Our own check stopped none of them." in text
    assert "## What went wrong\n\nNothing.\n\n## Errors\n\nNone.\n\n## What it costs" in text
    assert "The code: commit abc1234.\n" in text, "the same one did the scoring"

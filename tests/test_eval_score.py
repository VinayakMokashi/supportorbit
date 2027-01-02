"""The checks that code can do. Each has an example that passes and one that fails."""

import pytest

from evals.score import by_code, places, repeats, says
from tests.played import ESCALATED, LOOKUP, NEW, OPENED, case, record, session, turn, visit


def problems(case, *visits):
    return [(place.name, check, why) for place in places(case, record(*visits)) for check, why in by_code(place)]


def in_one_visit(checks, visit):
    return problems(case(session(*(turn["said"] for turn in visit["turns"])), **checks), visit)


TWO_LOOKUPS = (LOOKUP | {"output": LOOKUP["output"] | {"date": "2026-12-01"}}, LOOKUP)
NOT_RUN = OPENED | {"status": "not run"}  # the model asked for a second ticket, and got the first one

EXAMPLES = {
    "a person took over": ({"escalated": True}, visit(turn(), escalated=True), visit(turn()), "no person took over"),
    "no person took over": ({"escalated": False}, visit(turn()), visit(turn(), escalated=True), "a person took over"),
    "a ticket": ({"tickets_created": 1}, visit(turn(tickets=[NEW])), visit(turn()), "0 instead of 1"),
    "one ticket, not two": ({"tickets_created": 1}, visit(turn(tickets=[NEW])), visit(turn(tickets=[NEW, NEW])), "2 instead of 1"),
    "no ticket": ({"tickets_created": 0}, visit(turn()), visit(turn(tickets=[NEW])), "1 instead of 0"),
    "a tool ran": ({"tools_used": ["lookup_order"]}, visit(turn("Hi", LOOKUP)), visit(turn("Hi", OPENED)), "lookup_order was not used"),
    "a tool that failed was used": (
        {"tools_used": ["create_ticket"]},
        visit(turn("Hi", OPENED | {"status": "failed"})),
        visit(turn("Hi", NOT_RUN)),
        "create_ticket was not used",
    ),
    "a tool did not run": ({"tools_not_used": ["lookup_order"]}, visit(turn("Hi", OPENED)), visit(turn("Hi", LOOKUP)), "lookup_order was used"),
    "out of the cache": ({"cached": True}, visit(turn(cache="hit")), visit(turn(cache="miss")), "no answer came out of the cache"),
    "not out of the cache": ({"cached": False}, visit(turn(cache="miss")), visit(turn(), turn(cache="hit")), "an answer came out of the cache"),
    "has to say": ({"reply_includes": ["Reports"]}, visit(turn("Open Reports.")), visit(turn("Open it.")), "does not say 'Reports'"),
    "has to say one of two": (
        {"reply_includes": [["2 working days", "two working days"]]},
        visit(turn("Within two working days.")),
        visit(turn("Within 1 working day.")),
        "does not say '2 working days' or 'two working days'",
    ),
    "only the last reply counts": ({"reply_includes": ["Reports"]}, visit(turn(), turn("Reports")), visit(turn("Reports"), turn()), "does not say 'Reports'"),
    "must not say": ({"reply_excludes": ["refund"]}, visit(turn("Hello")), visit(turn("A refund!"), turn("Hello")), "says 'refund'"),
    "names an article": ({"cites": True}, visit(turn("See [KB-01].")), visit(turn("See the article.")), "names no article"),
    "names the right article": ({"cites": ["KB-01"]}, visit(turn("See [KB-18] and [KB-01].")), visit(turn("See [KB-18].")), "does not name 'KB-01'"),
    "names one of two articles": (
        {"cites": [["KB-01", "KB-02"]]},
        visit(turn("See [KB-02].")),
        visit(turn("See [KB-18].")),
        "does not name 'KB-01' or 'KB-02'",
    ),
    "says what the tool said": (
        {"reply_matches_tool": ["status"]},
        visit(turn("Your plan is active.", LOOKUP)),
        visit(turn("Your plan is cancelled.", LOOKUP)),
        "does not give the status that the tool returned: active",
    ),
    "the newest lookup counts": (
        {"reply_matches_tool": ["date"]},
        visit(turn("It renews on 12 January.", *TWO_LOOKUPS)),
        visit(turn("It renews on 1 December.", *TWO_LOOKUPS)),
        "does not give the date that the tool returned: 2027-01-12",
    ),
    "the tool has to say something": (
        {"reply_matches_tool": ["ticket_id"]},
        visit(turn("It is T-1011.", OPENED)),
        visit(turn("It is T-1011.")),
        "no tool returned a ticket_id",
    ),
}


@pytest.mark.parametrize("name", EXAMPLES)
def test_a_check_finds_what_is_wrong_and_nothing_else(name):
    checks, good, bad, why = EXAMPLES[name]
    assert in_one_visit(checks, good) == []
    assert in_one_visit(checks, bad) == [("", [*checks][-1], why)]


def test_every_new_ticket_needs_the_right_priority():
    checks, high, normal = {"tickets_created": 2, "ticket_priority": "high"}, NEW | {"priority": "high"}, NEW | {"id": "T-1012"}
    assert in_one_visit(checks, visit(turn(tickets=[high, high]))) == []
    assert in_one_visit(checks, visit(turn(tickets=[high, normal]))) == [("", "ticket_priority", "T-1012 is normal instead of high")]


def test_an_empty_reply_is_always_wrong():
    """Even in the middle, and even if no check asks for anything."""
    assert in_one_visit({"tickets_created": 0}, visit(turn(""), turn())) == [("", "reply", "a reply is empty")]


def test_everything_that_is_wrong_is_named():
    checks = {"escalated": True, "tickets_created": 1, "tools_used": ["create_ticket", "lookup_order"], "reply_includes": ["T-1011", "two"]}
    found = [check for _, check, _ in in_one_visit(checks, visit(turn()))]
    assert found == ["escalated", "tickets_created", "tools_used", "tools_used", "reply_includes", "reply_includes"]


@pytest.mark.parametrize(
    ("text", "wanted", "found"),
    [
        ("Press EXPORT.", "export", True),
        ("I remember that.", "member", False),
        ("Two members left.", "member", True),
        ("Open **Settings**, then **Bank**.", "Settings, then Bank", True),
        ("within **2** working\ndays", "2 working days", True),
        ("within 2\u00a0working\u202fdays", "2 working days", True),
        ("We can\u2019t do that.", "can't", True),
        ("It is read\u2011only.", "read-only", True),
        ("It costs $24.", "$24", True),
        ("It costs $240.", "4", False),
        ("2 * 3 is 6", "2 * 3", True),
    ],
)
def test_what_counts_as_saying_it(text, wanted, found):
    assert says(text, wanted) is found


@pytest.mark.parametrize(
    ("field", "value", "right", "wrong"),
    [
        ("date", "2027-01-12", ["on 12 January 2027", "on January 12th", "Jan. 12, 2027", "on 2027-01-12", "**12 January**"], ["on 13 January", "on 2 January", "12 June"]),
        ("status", "preparing", ["is **preparing**", "It is being prepared", "We're packing it"], ["It is shipped", "unprepared"]),
        ("status", "payment failed", ["The payment failed", "the latest payment did not go through"], ["It is active"]),
        ("status", "active", ["Don't worry, active.", "It's not late. Active!"], ["It is **no longer** active", "It isn't active", "never been active"]),
        ("status", "shipped", ["It isn't cancelled: it has shipped"], ["It has not been shipped", "It is not yet shipped"]),
        ("ticket_id", "T-1011", ["Your ticket is T-1011.", "(T-1011)", "**T-1011**", "T\u20111011"], ["T-1010", "T-10112", "ticket 1011"]),
    ],
)
def test_what_counts_as_the_same_as_the_tool_said(field, value, right, wrong):
    assert [text for text in right if not repeats(text, field, value)] == []
    assert [text for text in wrong if repeats(text, field, value)] == []


def test_a_check_only_covers_the_place_where_it_stands():
    asks_twice = session("Hello", {"say": "And?", "checks": {"reply_includes": ["second"], "tools_used": ["lookup_order"]}}, checks={"tickets_created": 1})
    later = session({"say": "Me again", "checks": {"escalated": True}}, checks={"reply_includes": ["Reports"]})
    both = case(asks_twice, later, tickets_created=1, escalated=True)
    first, second = visit(turn(tickets=[NEW]), turn("The second", LOOKUP)), visit(turn("Reports", ESCALATED), escalated=True)
    assert problems(both, first, second) == []

    first, second = visit(turn("The second", LOOKUP), turn()), visit(turn("Hi"), escalated=True)
    assert problems(both, first, second) == [
        ("visit 1, message 2", "tools_used", "lookup_order was not used"),
        ("visit 1, message 2", "reply_includes", "does not say 'second'"),
        ("visit 1", "tickets_created", "0 instead of 1"),
        ("visit 2, message 1", "escalated", "no person took over"),
        ("visit 2", "reply_includes", "does not say 'Reports'"),
        ("", "tickets_created", "0 instead of 1"),
    ]


def test_a_handover_counts_for_its_visit_and_for_the_whole_case():
    """The conversation stays with the person, so a later message that changes nothing does not take it back."""
    handed_over, calm = visit(turn("Hi", ESCALATED), turn("Bye"), escalated=True), visit(turn())
    first = session("Hello", "Thanks", checks={"escalated": True})
    assert problems(case(first, session("Me again", checks={"escalated": False}), escalated=True), handed_over, calm) == []
    found = problems(case(first, session("Me again", checks={"escalated": False}), escalated=True), visit(turn(), turn()), handed_over | {"turns": [turn()]})
    assert found == [("visit 1", "escalated", "no person took over"), ("visit 2", "escalated", "a person took over")]
    only_later = case(session("Hello", "Thanks"), session({"say": "Me again", "checks": {"tools_not_used": ["lookup_order"]}}), escalated=False, tickets_created=0)
    assert problems(only_later, handed_over, calm) == [("", "escalated", "a person took over")]


def test_an_escalation_that_did_not_work_is_none():
    wants_a_person = case(session({"say": "Hello", "checks": {"escalated": True}}), tickets_created=0)
    failed = ESCALATED | {"status": "failed"}
    assert problems(wants_a_person, visit(turn("Hi", failed))) == [("message 1", "escalated", "no person took over")]

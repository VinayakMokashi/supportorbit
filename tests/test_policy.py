"""The support policy is a document, but prompts, code and eval cases point to its rule numbers."""

import re

import pytest

from evals.schema import CASES_DIR, load_cases

POLICY = (CASES_DIR.parent.parent / "docs" / "policy" / "support-policy.md").read_text(encoding="utf-8")
RULES, MAPPING = POLICY.split("## 10. Where each requirement is covered")
DEFINED = re.findall(r"\*\*(P-\d\d) ", RULES)
HANDOVER_RULES = [f"P-{number}" for number in range(12, 20)]
PRIORITIES = dict(re.findall(r"^\| \*\*(P-\d\d) .*\| (\w+) \|$", RULES, re.M))  # rule -> priority
TIMES = dict(re.findall(r"^\| (urgent|high|normal|low) \| (\d+ working \w+) \|$", RULES, re.M))  # priority -> time


def test_every_rule_number_is_used_once():
    """Not in order on purpose: a rule added later gets the next free number, wherever it stands."""
    assert sorted(DEFINED) == [f"P-{number:02d}" for number in range(1, len(DEFINED) + 1)]


def test_every_rule_that_is_mentioned_exists():
    assert set(re.findall(r"P-\d\d", POLICY)) == set(DEFINED)


def test_every_rule_serves_a_requirement():
    assert set(re.findall(r"P-\d\d", MAPPING)) == set(DEFINED)


def test_every_requirement_has_a_rule():
    rows = [line for line in MAPPING.splitlines() if line.startswith("|")][2:]
    assert len(rows) == 9, "five guardrail requirements, sample queries 3, 5 and 6, and our own additions"
    assert all(re.search(r"P-\d\d", row) for row in rows)


def test_every_handover_has_a_priority_with_a_response_time():
    assert list(PRIORITIES) == HANDOVER_RULES
    assert set(PRIORITIES.values()) <= set(TIMES)
    assert len(TIMES) == 4


@pytest.mark.parametrize("case", load_cases(), ids=lambda case: case.id)
def test_cases_point_to_real_rules(case):
    assert set(case.policy) <= set(DEFINED)
    if case.checks.escalated:
        assert set(case.policy) & set(HANDOVER_RULES), "name the rule that causes the handover"


@pytest.mark.parametrize("case", [case for case in load_cases() if case.checks.escalated], ids=lambda case: case.id)
def test_cases_expect_the_priority_and_time_of_their_rule(case):
    """One message, one ticket, at the highest priority of the rules that apply (P-20). It may be a later visit that needs the person."""
    order = ["urgent", "high", "normal", "low"]
    expected = min((PRIORITIES[rule] for rule in case.policy if rule in PRIORITIES), key=order.index)
    turns = [turn for session in case.sessions for turn in session.turns]
    checks = [case.checks, *(part.checks for part in [*case.sessions, *turns] if part.checks)]
    assert expected in [check.ticket_priority for check in checks]
    assert any(TIMES[expected] in choice for check in checks for choice in check.reply_includes), "the promised time"

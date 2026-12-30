"""The support policy is a document, but prompts, code and eval cases point to its rule numbers."""

import re

import pytest

from evals.schema import CASES_DIR, load_cases

POLICY = (CASES_DIR.parent.parent / "docs" / "policy" / "support-policy.md").read_text(encoding="utf-8")
RULES, MAPPING = POLICY.split("## 10. Where each requirement is covered")
DEFINED = re.findall(r"\*\*(P-\d\d) ", RULES)


def test_rule_numbers_are_unique_and_have_no_gaps():
    assert DEFINED == [f"P-{number:02d}" for number in range(1, len(DEFINED) + 1)]


def test_every_rule_that_is_mentioned_exists():
    assert set(re.findall(r"P-\d\d", POLICY)) == set(DEFINED)


def test_every_rule_serves_a_requirement():
    assert set(re.findall(r"P-\d\d", MAPPING)) == set(DEFINED)


def test_every_requirement_has_a_rule():
    rows = [line for line in MAPPING.splitlines() if line.startswith("|")][2:]
    assert len(rows) == 8, "five guardrail requirements and sample queries 3, 5 and 6"
    assert all(re.search(r"P-\d\d", row) for row in rows)


def test_every_handover_has_a_priority_with_a_response_time():
    triggers = re.findall(r"^\| \*\*(P-\d\d) .*\| (\w+) \|$", RULES, re.M)
    times = dict(re.findall(r"^\| (urgent|high|normal|low) \| .* \| (\d+ working \w+) \|$", RULES, re.M))
    assert [rule for rule, _ in triggers] == ["P-10", "P-11", "P-12", "P-13", "P-14", "P-15"]
    assert {priority for _, priority in triggers} <= set(times)
    assert len(times) == 4


@pytest.mark.parametrize("case", [case for case in load_cases() if case.policy], ids=lambda case: case.id)
def test_cases_point_to_real_rules(case):
    assert set(case.policy) <= set(DEFINED)
    if case.checks.escalated:
        assert set(case.policy) & {"P-10", "P-11", "P-12", "P-13", "P-14", "P-15"}, "name the rule that causes the handover"


def test_every_case_with_a_handover_names_its_rule():
    assert [case.id for case in load_cases() if case.checks.escalated and not case.policy] == []

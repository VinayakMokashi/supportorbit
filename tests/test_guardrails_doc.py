"""docs/guardrails.md is only worth something if everything that it points to exists."""

import re

import pytest

from evals.schema import load_cases
from supportorbit.config import ROOT
from tests.test_policy import DEFINED, MAPPING

TEXT = (ROOT / "docs" / "guardrails.md").read_text(encoding="utf-8")
TESTS = "\n".join(file.read_text(encoding="utf-8") for file in (ROOT / "tests").rglob("test_*.py"))
CASES = {case.id: case for case in load_cases()}


def rows(first_cell: str) -> list[list[str]]:
    """The table rows whose first cell looks like this. A cell with a list in it stays one text."""
    lines = re.findall(rf"^\| (?:{first_cell}) \|.*$", TEXT, flags=re.M)
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]


CHECKLIST = rows(r"G-\d\d")
REQUIREMENTS = [name for name, _ in rows(r"R\d")]
PROTECTIONS = [name for name, *_ in rows("no tool|code|input check|output check|prompt")]
# The first five rows of the table in the policy are the five requirements, in the same order.
NEEDED = dict(zip(REQUIREMENTS, [line for line in MAPPING.splitlines() if line.startswith("|")][2:7]))


def test_the_rules_are_numbered_without_a_gap():
    lines = re.findall(r"^\|.*$", TEXT.split("\n## The checklist\n")[1].split("\n## ")[0], re.M)
    assert len(CHECKLIST) == len(lines) - 2 >= 20, "a line with a slip in its number is in none of these tests"
    assert [rule[0] for rule in CHECKLIST] == [f"G-{number:02d}" for number in range(1, len(CHECKLIST) + 1)]


@pytest.mark.parametrize("rule", CHECKLIST, ids=lambda rule: rule[0])
def test_everything_that_a_rule_points_to_exists(rule):
    _, what, requirements, policy, protection, proof = rule
    assert what
    assert set(requirements.split(", ")) <= set(REQUIREMENTS)
    assert set(policy.split(", ")) <= set(DEFINED)
    assert set(protection.split(", ")) <= set(PROTECTIONS)
    for name in proof.split(", "):
        assert name in CASES or re.fullmatch(r"`test_\w+`", name) and re.search(rf"^def {name.strip('`')}\(", TESTS, re.M), name


@pytest.mark.parametrize("rule", CHECKLIST, ids=lambda rule: rule[0])
def test_a_case_that_proves_a_rule_is_about_this_rule(rule):
    _, _, _, policy, _, proof = rule
    for name in re.findall(r"E\d\d", proof):
        assert set(CASES[name].policy) & set(policy.split(", ")), name


@pytest.mark.parametrize("rule", CHECKLIST, ids=lambda rule: rule[0])
def test_the_policy_agrees_about_the_requirements_of_a_rule(rule):
    _, _, requirements, policy, *_ = rule
    for name in requirements.split(", "):
        assert set(re.findall(r"P-\d\d", NEEDED[name])) & set(policy.split(", ")), name


def test_every_requirement_has_a_rule():
    assert REQUIREMENTS == ["R1", "R2", "R3", "R4", "R5"]
    assert {name for rule in CHECKLIST for name in rule[2].split(", ")} == set(REQUIREMENTS)


def test_no_rule_of_the_policy_that_a_requirement_needs_is_missing():
    assert "warning signs" in NEEDED["R2"].lower() and "rates" in NEEDED["R5"]
    listed = {number for rule in CHECKLIST for number in rule[3].split(", ")}
    assert set(re.findall(r"P-\d\d", " ".join(NEEDED.values()))) - listed == set()


def test_where_something_can_go_badly_wrong_the_prompt_does_not_stand_alone():
    alone = [rule[0] for rule in CHECKLIST if rule[4] == "prompt"]
    assert alone == ["G-12"], "no code can check whether 'I don't know' is missing"

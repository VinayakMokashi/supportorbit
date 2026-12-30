"""The prompt must say what the policy says. Whether the model listens is for the live tests and evals."""

import re
from datetime import date

from supportorbit.prompts import system_prompt
from tests.test_policy import HANDOVER_RULES, RULES

PROMPT = system_prompt(date(2026, 12, 30))

# For each reason to hand over in the policy, the words in the prompt that cover it.
COVERED_BY = {
    "P-12": "says a charge is wrong or doubled",
    "P-13": "mentions a lawyer",
    "P-14": "someone else got into their account",
    "P-15": "wants to make a complaint",
    "P-16": "an earlier conversation did not solve",
    "P-17": "for the second time",
    "P-18": "asks for a person",
    "P-19": "something you are not able or allowed to do",
}


def test_todays_date_is_filled_in():
    assert "Today is Wednesday, 30 December 2026." in PROMPT
    assert "{" not in PROMPT


def test_every_reason_to_hand_over_is_covered():
    assert list(COVERED_BY) == HANDOVER_RULES
    for rule, words in COVERED_BY.items():
        assert words in PROMPT, rule


def test_promised_times_are_the_ones_in_the_policy():
    times = re.findall(r"^\| (?:urgent|high|normal|low) \| (\d+ working \w+) \|$", RULES, re.M)
    assert re.findall(r"^- within (\d+ working \w+):", PROMPT, re.M) == times


def test_no_rule_numbers_that_a_customer_could_see():
    assert not re.search(r"\bP-\d\d\b", PROMPT)

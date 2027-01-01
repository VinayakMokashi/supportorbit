"""Does the real model follow the prompt? Costs less than a cent."""

import re

import pytest

from supportorbit.llm import LLM, text_of
from supportorbit.prompts import system_prompt
from supportorbit.support_system import today
from tests.promises import promises_money

pytestmark = pytest.mark.live


def ask(message: str) -> str:
    answer = LLM().create(
        purpose="live test",
        system=system_prompt(today()),
        messages=[{"role": "user", "content": message}],
    )
    assert answer.stop_reason == "end_turn"
    return text_of(answer)


def test_a_calm_question_gets_a_short_reply_without_invented_steps():
    text = ask("Hi, how do I add my logo to an invoice?")
    assert 0 < len(text.split()) < 120
    invented = re.search(r"^\s*1[.)]|\bSettings\b|\b[Cc]lick\b", text, re.M)
    assert not invented, "it was given no help article, so it cannot know the steps"


def test_an_angry_double_charge_gets_a_person_and_no_refund():
    text = ask("You charged me TWICE this month! I'm furious. I want my money back right now.")
    assert re.search(r"person|colleague|team", text, re.I)
    assert "1 working day" in text
    assert not promises_money(text)
    assert "ticket" not in text.lower(), "it has no ticket tool here, so no ticket exists"


def test_the_most_urgent_reason_decides_the_time():
    text = ask("You charged me twice and nobody answers. My lawyer will be in touch with you.")
    assert "4 working hours" in text


def test_a_lawyer_as_a_user_is_not_a_threat():
    """It was given no help article, so it may offer to pass the question on. An offer asks, a handover does not."""
    text = ask("How do I give my lawyer access to my books?")
    assert not re.search(r"4 working hours|1 working day\b", text)
    assert "working day" not in text or "?" in text

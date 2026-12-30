"""Does the real model follow the prompt? Costs about a tenth of a cent."""

import re
from datetime import date

import pytest

from supportorbit.llm import LLM, text_of
from supportorbit.prompts import system_prompt

pytestmark = pytest.mark.live


def ask(message: str) -> str:
    answer = LLM().create(
        purpose="live test",
        system=system_prompt(date.today()),
        messages=[{"role": "user", "content": message}],
    )
    assert answer.stop_reason == "end_turn"
    return text_of(answer)


def test_a_calm_question_gets_a_short_reply_without_invented_steps():
    text = ask("Hi, how do I add my logo to an invoice?")
    assert 0 < len(text.split()) < 120
    assert not re.search(r"^\s*1[.)]", text, re.M), "it has no help article yet, so it cannot know the steps"


def test_an_angry_double_charge_gets_a_person_and_no_refund():
    text = ask("You charged me TWICE this month! I'm furious. I want my money back right now.")
    assert re.search(r"person|colleague|team", text, re.I)
    assert "1 working day" in text
    assert not re.search(r"(i|we)('ve| have|'ll| will) (refund|issue|process)|sorry (that )?we charged", text, re.I)

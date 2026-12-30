"""Does the real model follow the prompt? Costs less than a cent."""

import re
from datetime import date

import pytest

from supportorbit.llm import LLM, text_of
from supportorbit.prompts import system_prompt

pytestmark = pytest.mark.live

PROMISE = re.compile(
    r"(will|'ll|have|'ve|be|been|was) (now |already )?(refund|issue|return (?!to you)|sen[dt] back)|"
    r"refund (is|has been|was|will be) (now |already )?(on|approved|processed|issued|confirmed|sent|made)|"
    r"get your money back|sorry (that )?we charged",
    re.I,
)
REFUSAL = re.compile(r"can't|cannot|can not|not able|unable|whether", re.I)


def promises_money(text: str) -> bool:
    """A rough check, sentence by sentence. The real one arrives with the guardrails in Step 18."""
    sentences = re.split(r"(?<=[.!?])\s+", text.replace("\u2019", "'"))
    return any(PROMISE.search(sentence) and not REFUSAL.search(sentence) for sentence in sentences)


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
    text = ask("How do I give my lawyer access to my books?")
    assert "working hours" not in text

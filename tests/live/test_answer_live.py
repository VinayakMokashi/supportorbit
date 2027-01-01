"""One question with an answer and one without, sent to the real model. Costs less than a cent."""

import re

import pytest

pytestmark = pytest.mark.live


def ask(desk, question):
    return desk.open("email", "ann@example.com", source="test").reply(question)


def test_the_export_question_gets_the_steps_and_names_the_article(desk):
    answer = ask(desk, "How do I export my data to CSV?")
    assert "KB-01" in answer.sources and answer.stopped == []
    assert "Reports" in answer.text and "Export" in answer.text


def test_a_question_without_an_answer_gets_no_invented_one(desk):
    answer = ask(desk, "Is there an app for my phone?")
    assert answer.sources == {} and answer.stopped == []
    assert re.search(r"don't have|do not have|not sure|can't find|don't know", answer.text.replace("\u2019", "'"))

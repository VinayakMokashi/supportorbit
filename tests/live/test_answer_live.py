"""One question with an answer and one without, sent to the real model. Costs less than a tenth of a cent."""

import re

import pytest

from supportorbit.kb.answer import answer_from_kb
from supportorbit.kb.index import build_index, open_index
from supportorbit.llm import LLM
from supportorbit.support_system import today

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    folder = tmp_path_factory.mktemp("index")
    build_index(index_folder=folder)
    return open_index(index_folder=folder)


def test_the_export_question_gets_the_steps_and_names_the_article(index):
    answer = answer_from_kb("How do I export my data to CSV?", index, LLM(), today())
    assert "KB-01" in answer.sources
    assert set(re.findall(r"KB-\d\d", answer.text)) == set(answer.sources), "it names an article that it was not given"
    assert "Reports" in answer.text and "Export" in answer.text


def test_a_question_without_an_answer_gets_no_invented_one(index):
    answer = answer_from_kb("Is there an app for my phone?", index, LLM(), today())
    assert answer.sources == {}
    assert re.search(r"don't have|do not have|not sure|can't find|don't know", answer.text.replace("\u2019", "'"))

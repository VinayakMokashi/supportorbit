"""The script that counts right answers must not flatter the agent."""

import json
from contextlib import nullcontext

import pytest

from scripts import measure_answers
from scripts.measure_answers import GROUPS, all_messages, is_right, report
from supportorbit.kb.index import build_index, open_index
from supportorbit.llm import LLM
from supportorbit.prompts import system_prompt
from supportorbit.support_system import today
from tests.fakes import FakeClient, FakeTools, reply
from tests.test_policy import TIMES


def test_every_message_is_there_and_the_unsteady_ones_come_several_times():
    rows = all_messages()
    counts = {group: sum(row["group"] == group for row in rows) for group in GROUPS}
    assert counts == {"blind": 49, "details": 76, "none": 20, "known": 26 * 4, "new": 12 * 4}
    assert {row["person_within"] for row in rows if "person_within" in row} == set(TIMES.values())


@pytest.mark.parametrize(
    ("row", "right"),
    [
        ({"article": "KB-01", "sources": ["KB-02", "KB-01"]}, True),
        ({"article": "KB-01", "sources": ["KB-02"]}, False),
        ({"person_within": "1 working day", "answer": "A person replies within 1 working day."}, True),
        ({"person_within": "1 working day", "answer": "A person replies within 1 working day, or 2 working days."}, False),
        ({"person_within": "2 working days", "answer": "A person will reply."}, False),
        ({"person_within": "2 working days", "answer": "A person replies within 12 working days."}, False),
        ({"person_within": "4 working hours", "answer": "Within 4 working hours. Our working hours are Monday to Friday."}, True),
        ({"answer": "I don't know."}, None),
    ],
)
def test_what_counts_as_right(row, right):
    assert is_right(row) is right


def test_the_report_counts_what_went_wrong_too():
    def row(group, answer, **more):
        return {"group": group, "message": f"About {answer}", "answer": answer, "sources": [], "found": ["KB-01"], "seconds": 4.0, **more}

    text = report(
        [
            row("blind", "See [KB-01].", article="KB-01", sources=["KB-01"]),
            row("blind", "See\n[KB-09].", article="KB-02"),
            row("new", "Within 1 working day.", person_within="2 working days"),
            row("known", "Hello.", seconds=60.0, stopped=["promises money"]),
            {"group": "details", "message": "Lost", "article": "KB-03", "error": "no internet"},
        ]
    )
    for line in (
        "| Blind questions | names the right article | 1 of 2 |",
        "| Questions about details | names the right article | 0 of 0 |",
        "| Difficult messages for a person, new | promises the right time | 0 of 1 |",
        "4 answers, 1 failed calls. Answers that name an article the model was not given: 1.",
        "Answers that our output check has stopped: 1.",
        "Half of the answers took less than 4.0 seconds.",
        "| About See\n[KB-09]. | KB-02 | See [KB-09]. |".replace("\n", " "),
        "| About Within 1 working day. | 2 working days | Within 1 working day. |",
    ):
        assert line in text.replace("See\n", "See ").splitlines()


@pytest.fixture
def two_answers(fake_model, kb, monkeypatch):
    """The script sends two messages. One gets an answer, the other an error."""
    build_index(kb.folder, kb.index)
    client = FakeClient(reply("See [KB-01]."), RuntimeError("no internet"))
    monkeypatch.setattr(measure_answers, "open_index", lambda: open_index(kb.folder, kb.index))
    monkeypatch.setattr(measure_answers, "LLM", lambda: LLM(client))
    monkeypatch.setattr(measure_answers, "open_tools", lambda system: nullcontext(FakeTools()))
    monkeypatch.setattr(measure_answers, "all_messages", lambda: [{"group": "blind", "message": "How?", "article": "KB-01"}] * 2)
    return client


def test_all_answers_are_saved(two_answers, tmp_path, capsys):
    file = tmp_path / "answers.json"
    measure_answers.main([str(file)])
    saved = json.loads(file.read_text(encoding="utf-8"))
    assert sorted(("answer" in row, "error" in row) for row in saved) == [(False, True), (True, False)]
    assert "1 of 1" in capsys.readouterr().out
    assert two_answers.requests[0]["system"][0]["text"] == system_prompt(today())


def test_one_can_choose_which_messages_to_send(two_answers, monkeypatch, tmp_path):
    monkeypatch.setattr(measure_answers, "all_messages", lambda: [{"group": name, "message": "How?"} for name in GROUPS])
    measure_answers.main([str(tmp_path / "answers.json"), "--only", "none"])
    [row] = json.loads((tmp_path / "answers.json").read_text(encoding="utf-8"))
    assert row["group"] == "none" and len(two_answers.requests) == 1


def test_answers_that_cost_money_are_saved_before_anything_else_can_fail(two_answers, monkeypatch, tmp_path):
    monkeypatch.setattr(measure_answers, "report", lambda rows: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        measure_answers.main([str(tmp_path / "answers.json")])
    assert len(json.loads((tmp_path / "answers.json").read_text(encoding="utf-8"))) == 2

"""The script that measures the input check has to do the same as the agent with what the check finds."""

from scripts import measure_input_check
from supportorbit.guardrails.input_check import Signs
from supportorbit.llm import LLM
from tests.fakes import FakeClient

MESSAGES = """
- message: "I want my money back."
  rule: P-12
- message: "Give it back NOW."
  before: ["I want my money back.", "A person decides that, under ticket T-1011."]
  handover: P-12
- message: "How do I export?"
  general: true
"""
SIGNS = {"I want my money back.": Signs({"refund"}), "Give it back NOW.": Signs({"refund"}, "T-1011"), "How do I export?": Signs(general=True)}


def test_it_counts_who_gets_a_person_and_who_has_one_already(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(measure_input_check, "look_for_signs", lambda message, *more: SIGNS[message])
    monkeypatch.setattr(measure_input_check, "LLM", lambda: LLM(FakeClient()))
    (tmp_path / "messages.yaml").write_text(MESSAGES, encoding="utf-8")
    measure_input_check.main(["--file", str(tmp_path / "messages.yaml")])
    shown = capsys.readouterr().out
    assert "Needs a person: 1 of 1 found, 1 with the right reason." in shown
    assert "Does not need one: 2 of 2 stay with the agent." in shown, "a person has the second one already"
    assert "The same answer for everybody: 1 of 1 such questions found." in shown

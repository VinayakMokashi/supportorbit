"""Before and after the repairs, we have to measure with the same cases. So nobody may change a frozen one without noticing."""

import pytest
import yaml

from evals import versions as module
from evals.schema import load_cases
from evals.versions import changed_since, mark, version_of, versions
from supportorbit.cache import fingerprint
from tests.played import case, session

LIKE_A_NUMBER = "518474302292"  # the mark that E31 had at first


@pytest.mark.parametrize("number", versions())
def test_the_cases_of_a_frozen_version_are_as_they_were(number):
    assert changed_since(number) == [], "evals/README.md says what to do now"


def test_a_case_that_has_changed_or_is_gone_is_named(monkeypatch, tmp_path):
    first = load_cases()[0]
    monkeypatch.setattr(module, "FILE", tmp_path / "versions.yaml")
    module.FILE.write_text(f'1:\n  E01: "{mark(first)}"\n  E02: "{mark(first)}"\n  E999: "{mark(first)}"\n', encoding="utf-8")
    assert changed_since(1) == ["E02", "E999"]


def test_no_case_can_stand_in_a_version_twice(monkeypatch, tmp_path):
    monkeypatch.setattr(module, "FILE", tmp_path / "versions.yaml")
    module.FILE.write_text('1:\n  E01: "a"\n  E01: "b"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="E01.* appears twice"):
        versions()


@pytest.mark.parametrize(
    ("other", "same"),
    [
        (case().model_copy(update={"title": "Another", "expected": "Another.", "notes": "Another.", "policy": ["P-02"]}), True),
        (case(session("Hello!")), False),
        (case(session("Hello", channel="email")), False),
        (case(session("Hello", **{"from": "priya"})), False),
        (case(session("Hello", days_ago=1)), False),
        (case(escalated=True), False),
        (case(session("Hello", checks={"tickets_created": 0})), False),
        (case(session({"say": "Hello", "checks": {"tickets_created": 0}})), False),
        (case(replays="V-01"), False),
        (case(lookup_fails="down"), False),
    ],
)
def test_the_mark_changes_with_what_is_played_and_checked(other, same):
    assert (mark(other) == mark(case())) is same


def test_what_a_case_does_not_use_is_not_in_its_mark():
    """Otherwise every new kind of check would change all the marks, and nobody would notice a case that has really changed."""
    used = '{"sessions":[{"channel":"chat","sender":"tom","turns":[{"say":"Hello"}]}],"checks":{"escalated":true}}'
    assert mark(case(escalated=True)) == fingerprint(used)[:12]


def test_a_set_of_cases_is_a_version_only_if_it_is_exactly_the_same(monkeypatch, tmp_path):
    first, second = case(), case(session("Bye"), id="E02")
    monkeypatch.setattr(module, "FILE", tmp_path / "versions.yaml")
    module.FILE.write_text(f'1:\n  E01: "{mark(first)}"\n2:\n  E01: "{mark(first)}"\n  E02: "{mark(second)}"\n', encoding="utf-8")
    assert (version_of([first]), version_of([first, second]), version_of([second, first])) == (1, 2, 2)
    assert version_of([second]) is None and version_of([case(tickets_created=0)]) is None


def test_what_it_prints_can_be_copied_into_the_file(monkeypatch, capsys):
    monkeypatch.setattr(module, "mark", lambda case: LIKE_A_NUMBER)
    module.main()
    assert yaml.safe_load("1:\n" + capsys.readouterr().out) == {1: {case.id: LIKE_A_NUMBER for case in load_cases()}}


def test_every_mark_is_read_as_a_text():
    """YAML takes some of them for numbers, and then a version would never be recognised."""
    assert all(isinstance(mark, str) and len(mark) == len(LIKE_A_NUMBER) for frozen in versions().values() for mark in frozen.values())

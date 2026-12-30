"""Every eval case must be well formed. Whether the agent passes them is Step 25's job."""

from typing import get_args

import pytest

from evals.schema import CASES_DIR, Checks, Quality, load_cases

README = (CASES_DIR.parent / "README.md").read_text(encoding="utf-8")

GOOD = """
- id: E01
  title: A case
  sessions:
    - channel: chat
      from: tom
      turns: ["Hello", {say: "Where is my order?", checks: {tools_used: [lookup_order]}}]
  expected: Answers politely.
  checks: {escalated: false}
"""


def write(folder, text):
    (folder / "01-test.yaml").write_text(text, encoding="utf-8")
    return folder


def test_all_case_files_load():
    assert len(load_cases()) >= 7


def test_ids_are_unique_and_have_no_gaps():
    ids = [case.id for case in load_cases()]
    assert ids == [f"E{number:02d}" for number in range(1, len(ids) + 1)]


def test_the_six_sample_queries_come_first():
    cases = load_cases()
    assert [case.sample_query for case in cases[:6]] == [1, 2, 3, 4, 5, 6]
    assert all(case.sample_query is None for case in cases[6:])


def test_every_step_file_is_named_after_its_step():
    for path in CASES_DIR.iterdir():
        assert path.suffix == ".yaml", f"{path.name} would be ignored by the loader"
        assert path.name[:2].isdigit(), path.name


@pytest.mark.parametrize("name", [*Checks.model_fields, *get_args(Quality)])
def test_every_check_is_explained_in_the_readme(name):
    assert f"`{name}`" in README


def test_a_good_case_is_read_correctly(tmp_path):
    [case] = load_cases(write(tmp_path, GOOD))
    first, second = case.sessions[0].turns
    assert (first.say, first.checks) == ("Hello", None)
    assert second.checks.tools_used == ["lookup_order"]
    assert case.sessions[0].sender == "tom"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param("escalated: false", "esclated: false", id="misspelled check"),
        pytest.param("{escalated: false}", "{}", id="no checks at all"),
        pytest.param("channel: chat", "channel: fax", id="unknown channel"),
        pytest.param("[lookup_order]", "[issue_refund]", id="unknown tool"),
        pytest.param("id: E01", "id: case-1", id="bad id"),
        pytest.param("escalated: false", "judge: [be_nice]", id="undefined quality"),
        pytest.param("escalated: false", "tools_used: [create_ticket], tools_not_used: [create_ticket]", id="contradiction"),
        pytest.param("escalated: false", "tickets_created: 1, tools_not_used: [create_ticket]", id="impossible ticket"),
        pytest.param("- id: E01", "id: E01", id="not a list"),
    ],
)
def test_a_malformed_case_is_refused_and_the_file_is_named(tmp_path, old, new):
    assert old in GOOD
    with pytest.raises(ValueError, match="01-test.yaml"):
        load_cases(write(tmp_path, GOOD.replace(old, new)))

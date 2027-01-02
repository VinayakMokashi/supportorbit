"""The evidence of Step 28: does each page say what the saved runs say?"""

import json
import re

import pytest

from evals.compare import compare, why_not
from supportorbit.config import ROOT

HERE = ROOT / "docs" / "evidence" / "28-fixes"
ROUNDS = ["round-1", "round-2", "round-3"]
RUNS = {name: json.loads((HERE / name / "rows.json").read_text(encoding="utf-8")) for name in ("before", *ROUNDS)}
LATE = {("E04", "clear_next_steps"), ("E57", "reply_excludes"), ("E62", "reply_excludes")}  # written down in Step 27
BY_HAND = (HERE / "read-by-hand.md").read_text(encoding="utf-8")
RUN = (HERE / "run.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ROUNDS)
def test_the_comparison_is_what_the_program_says_about_the_two_runs(name):
    assert why_not(RUNS["before"], RUNS[name]) == []
    assert (HERE / name / "comparison.md").read_text(encoding="utf-8") == compare(RUNS["before"], RUNS[name], LATE)


def test_the_run_before_is_the_baseline():
    """Only its scoring ran once more, with the same checks, and nothing came out differently."""
    saved = json.loads((ROOT / "docs" / "evidence" / "27-error-analysis" / "baseline-corrected" / "rows.json").read_text(encoding="utf-8"))
    assert RUNS["before"]["rows"] == saved["rows"]
    assert {**RUNS["before"]["run"], "scoring_commit": ""} == {**saved["run"], "scoring_commit": ""}


@pytest.mark.parametrize(
    ("column", "name", "heading"),
    [(2, "before", "What the baseline said"), (3, "round-1", "What round 1 said"), (4, "round-2", "What round 2 said"), (5, "round-3", "What round 3 said")],
)
def test_the_words_that_were_counted_by_hand_stand_in_the_saved_replies(column, name, heading):
    said = {f"{one['case']}-{one['time']}": " ".join([*one["said"], *one["replies"]]) for one in RUNS[name]["rows"]}
    play, found = "", set()
    for line in BY_HAND.split(f"\n## {heading}\n")[1].split("\n## ")[0].splitlines():
        if match := re.match(r"\| (?:(E\d\d), time (\d))? ?\| (\d) \| (.*) \|$", line):
            play = f"{match[1]}-{match[2]}" if match[1] else play
            quotes = re.findall(r'"([^"]+)"', match[4])
            assert quotes and [text for text in quotes if text not in said[play]] == [], play
            found.add((match[3], play))
    *mistakes, total = ([cell.strip(" *") for cell in line.strip("| ").split("|")] for line in BY_HAND.splitlines() if line.startswith("| **"))
    counted = {cells[0][0]: re.findall(r"E\d\d-\d", cells[column]) for cells in mistakes}
    assert {(number, play) for number, plays in counted.items() for play in plays} == found
    assert [cells[column].split()[0] for cells in mistakes] == [str(len(plays)) if plays else "none" for plays in counted.values()]
    assert total[column] == f"{len({play for _, play in found})} of 10"


def test_the_measurement_of_the_input_check_is_what_the_answers_say():
    rows = json.loads((HERE / "input-check.json").read_text(encoding="utf-8"))
    person, alone = [one for one in rows if one["wanted"]], [one for one in rows if not one["wanted"]]
    for name, words in (("two_looks", "With a second look"), ("now", "With a third look")):
        found, stayed = sum(bool(one[name]) for one in person), sum(not one[name] for one in alone)
        line = next(line for line in RUN.splitlines() if line.strip("| *").startswith(words)).replace("*", "")
        assert f"| {found} of {len(person)} | {stayed} of {len(alone)} |" in line


def test_the_measurement_of_the_output_check_is_what_the_answers_say():
    rows = json.loads((HERE / "output-check.json").read_text(encoding="utf-8"))
    assert [one["name"] for one in rows if (one["looks"], one["stopped"]) != (len(one["what_it_said"]), sum(map(bool, one["what_it_said"])))] == []

    def counted(about: str, words: str, kind: str, from_a_case: set[bool]) -> str:
        some = [one for one in rows if (one["about"], one["words"], one["reply_is"]) == (about, words, kind) and one["name"].startswith("E") in from_a_case]
        return f"{sum(one['stopped'] for one in some)} of {sum(one['looks'] for one in some)}" if some else "not asked"

    who_is_right, our_team = ("who is right", ("before", "first try", "now")), ("our team", ("before", "now"))
    for begins, (about, times), *which in (
        ("Three good answers from E58", who_is_right, "good", {True}),
        ("Two good answers about other bugs", who_is_right, "good", {False}),
        ("Bad answers", who_is_right, "bad", {True, False}),
        ("Two good answers of the agent", our_team, "good", {True}),
        ("One more good answer", our_team, "good", {False}),
        ("Three bad answers", our_team, "bad", {True, False}),
    ):
        line = next(line for line in RUN.splitlines() if line.startswith(f"| {begins}")).replace("*", "")
        assert line.strip("| ").split(" | ")[1:] == [counted(about, time, *which) for time in times]

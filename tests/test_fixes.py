"""The evidence of Step 28: does each page say what the saved runs say?"""

import json
import re
import runpy

import pytest

from evals.compare import change_of, compare, percent, why_not, without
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


def test_the_table_at_the_top_is_what_the_saved_runs_say():
    lines = RUN.split("\n## In short\n")[1].split("\n## ")[0].splitlines()
    table = [[cell.strip(" *") for cell in line.strip("|").split("|")] for line in lines if line.startswith("|")]
    runs, decides = [run["rows"] for run in RUNS.values()], [without(run["rows"], LATE) for run in RUNS.values()]
    first = set(re.findall(r"E\d\d", next(cells[0] for cells in table if cells[0].startswith("The seven cases"))))
    others = {one["case"] for one in runs[0]} - first
    assert (len(first), len(others)) == (7, 55)

    def counted(rows: list[dict], cases: set[str]) -> str:
        results = [one["result"] for one in rows if one["case"] in cases]
        return f"{results.count('passed')} of {len(results)}"

    for begins, numbers in {
        "The seven cases": [counted(rows, first) for rows in decides],
        "The other 55 cases": [counted(rows, others) for rows in decides],
        "All 62 cases": [counted(rows, first | others) for rows in decides],
        "Chance alone": ["", *(percent(change_of(decides[0], rows).chance()) for rows in decides[1:])],
        "With the three checks": [counted(rows, first | others) for rows in runs],
        "By chance alone, if these three": ["", *(percent(change_of(runs[0], rows).chance()) for rows in runs[1:])],
        "Read by hand": [cell.strip(" *") for cell in BY_HAND.split("| **Plays with at least one of them** |")[1].splitlines()[0].strip("|").split("|")[1:]],
    }.items():
        assert next(cells[1:] for cells in table if cells[0].startswith(begins)) == numbers, begins


def test_the_repairs_did_not_break_more_than_luck_explains():
    """Of the cases that passed twice before, how many plays have failed since? And how often does that happen within the baseline?"""
    before, *rounds = (change_of(without(run["rows"], LATE), without(run["rows"], LATE)).before for run in RUNS.values())
    good = [id for id, passed in before.items() if passed == 2]
    failed = [sum(2 - passed[id] for id in good) for passed in rounds]
    assert f"{failed[0]}, {failed[1]} and {failed[2]} of {2 * len(good)} plays have failed since." in RUN
    once = sum(passed == 1 for passed in before.values())
    assert f"the other one failed in {once} of {2 * len(good) + once} cases." in RUN


def test_how_often_the_agent_is_sorry_for_the_trouble():
    """A side effect of repair 5. Only the handovers that the agent wrote itself count, and not our own fixed words."""
    counted = []
    for folder in (ROOT / "docs" / "evidence" / "26-baseline" / "baseline", *(HERE / name for name in ROUNDS)):
        plays = [(path.stem, json.loads(path.read_text(encoding="utf-8"))) for path in sorted((folder / "plays").glob("E*.json"))]
        turns = [(name, turn) for name, play in plays for visit in play["visits"] for turn in visit["turns"] if not turn["stopped"]]
        written = [(name, turn["reply"]) for name, turn in turns if any(event["kind"] == "escalation" for event in turn["events"])]
        sorry = [name for name, reply in written if re.search("sorry for (the|any) trouble", reply)]
        counted.append((len(sorry), len(written), sum(name.startswith("E52") for name in sorry)))
    (baseline, all0, _), (first, all1, _), (second, all2, _), (third, all3, _) = counted
    assert f"in {second} of {all2} in round 2 and in {third} of {all3} in round 3. Before, it was {baseline} of {all0} in the baseline and {first} of {all1} in round 1." in RUN
    assert [asked for *_, asked in counted] == [0, 0, 2, 2] and "E52: 4 of 4 times since then, and never before" in RUN


def test_both_checks_are_as_good_as_before():
    """The table of the last measurement says what the two programs have printed."""
    printed = (HERE / "both-checks.txt").read_text(encoding="utf-8")
    person, alone = re.search(r"Needs a person: (\d+ of \d+) found", printed)[1], re.search(r"Does not need one: (\d+ of \d+) stay", printed)[1]
    now = [person, alone]
    for half in printed.split("== The output check: ")[1:]:
        lines = re.findall(r"^  (\w+) +(\d+)  stopped or given a ticket: (\d+),", half, re.M)
        assert [kind for kind, *_ in lines] == [*"abcdefghij", "fine"]
        now += [f"{sum(int(line[2]) for line in some)} of {sum(int(line[1]) for line in some)}" for some in (lines[:-1], lines[-1:])]
    table = RUN.split("## Both checks, asked about everything once more\n")[1].split("\n## ")[0]
    assert [line.strip("| ").split(" | ")[-1] for line in table.splitlines() if re.match(r"\| (In|Out)put check", line)] == now


def test_all_rounds_in_one_pot_are_what_the_report_says():
    program = runpy.run_path(str(HERE / "how_many_plays.py"))
    before, rounds = program["passed"]("before"), [program["passed"](name) for name in ROUNDS]
    assert f"{sum(before.values())} of 124 plays before, {sum(sum(run.values()) for run in rounds)} of 372 after." in RUN
    assert f"By chance alone: {program['in_one_pot'](before, rounds):.1%}\n" in RUN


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

"""The baseline that we saved: is it whole, and do the plays, the rows and the report say the same?

Here the numbers are worked out without the code that wrote the report.
"""

import json
import re
from collections import Counter

import pytest

from evals.versions import versions
from supportorbit.config import ROOT

SAVED = ROOT / "docs" / "evidence" / "26-baseline" / "baseline"
RUN, ROWS = (json.loads((SAVED / "rows.json").read_text(encoding="utf-8"))[name] for name in ("run", "rows"))
REPORT = (SAVED / "report.md").read_text(encoding="utf-8")


def test_every_case_of_version_1_was_played_twice():
    wanted = {(id, time) for id in versions()[1] for time in (1, 2)}
    assert RUN["version"] == 1 and "version 1 of the eval set" in REPORT
    assert len(ROWS) == len(wanted) and {(one["case"], one["time"]) for one in ROWS} == wanted
    assert {file.stem for file in (SAVED / "plays").iterdir()} == {f"{id}-{time}" for id, time in wanted}


def test_the_rows_say_the_same_as_the_plays():
    for one in ROWS:
        visits = json.loads((SAVED / "plays" / f"{one['case']}-{one['time']}.json").read_text(encoding="utf-8"))["visits"]
        turns = [turn for visit in visits for turn in visit["turns"]]
        events = [event for part in (*turns, *({"events": visit["afterwards"]} for visit in visits)) for event in part["events"]]
        assert [(turn["said"], turn["reply"]) for turn in turns] == [*zip(one["said"], one["replies"], strict=True)], one["case"]
        assert sum(event.get("cost_usd", 0) for event in events) == pytest.approx(one["agent_usd"], abs=1e-6), one["case"]


def test_the_table_and_the_costs_are_what_the_rows_say():
    for id in versions()[1]:
        passed = sum(one["result"] == "passed" for one in ROWS if one["case"] == id)
        assert re.search(rf"^\| {id} \| .* \| {passed} of 2 \|", REPORT, re.M), id
    assert f"These {len(ROWS)} plays cost ${sum(one['agent_usd'] + one['grader_usd'] for one in ROWS):.4f}: " in REPORT


def test_the_headline_is_what_the_rows_say():
    results = Counter(one["result"] for one in ROWS)
    scored = results["passed"] + results["failed"]
    assert f"**{results['passed']} of {scored} plays passed: {100 * results['passed'] / scored:.1f}%.**" in REPORT
    assert results["error"] == len(ROWS) - scored


def test_a_play_passed_only_if_nothing_was_wrong():
    for one in ROWS:
        refused = [graded["check"] for graded in one["graded"] if not graded["met"]]
        assert (one["result"] == "passed") == (not one["problems"] and not one["error"]), one["case"]
        assert set(refused) <= {problem["check"] for problem in one["problems"]}, one["case"]


def test_failures_and_errors_stand_apart():
    failures, errors = REPORT.split("\n## What went wrong\n")[1].split("\n## What it costs\n")[0].split("\n## Errors\n")
    for result, part in (("failed", failures), ("error", errors)):
        assert [line for line in part.splitlines() if line.startswith("### ")] == [f"### {one['case']}, time {one['time']}" for one in ROWS if one["result"] == result]

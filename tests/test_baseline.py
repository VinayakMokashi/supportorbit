"""The runs that we saved, the baseline and the one after the repairs: is each of them whole, and do its plays, its rows and its
report say the same?

Here the numbers are worked out without the code that wrote the reports.
"""

import json
import re
from collections import Counter
from types import SimpleNamespace

import pytest

from evals.versions import versions
from supportorbit.config import ROOT

EVIDENCE = ROOT / "docs" / "evidence"
SAVED = {"baseline": EVIDENCE / "26-baseline" / "baseline", "round 1 of Step 28": EVIDENCE / "28-fixes" / "round-1", "round 2 of Step 28": EVIDENCE / "28-fixes" / "round-2"}


@pytest.fixture(params=SAVED.values(), ids=SAVED, scope="module")
def saved(request):
    whole = json.loads((request.param / "rows.json").read_text(encoding="utf-8"))
    return SimpleNamespace(plays=request.param / "plays", run=whole["run"], rows=whole["rows"], report=(request.param / "report.md").read_text(encoding="utf-8"))


def test_every_case_of_version_1_was_played_twice(saved):
    wanted = {(id, time) for id in versions()[1] for time in (1, 2)}
    assert saved.run["version"] == 1 and "version 1 of the eval set" in saved.report
    assert len(saved.rows) == len(wanted) and {(one["case"], one["time"]) for one in saved.rows} == wanted
    assert {file.stem for file in saved.plays.iterdir()} == {f"{id}-{time}" for id, time in wanted}


def test_the_rows_say_the_same_as_the_plays(saved):
    for one in saved.rows:
        visits = json.loads((saved.plays / f"{one['case']}-{one['time']}.json").read_text(encoding="utf-8"))["visits"]
        turns = [turn for visit in visits for turn in visit["turns"]]
        events = [event for part in (*turns, *({"events": visit["afterwards"]} for visit in visits)) for event in part["events"]]
        assert [(turn["said"], turn["reply"]) for turn in turns] == [*zip(one["said"], one["replies"], strict=True)], one["case"]
        assert sum(event.get("cost_usd", 0) for event in events) == pytest.approx(one["agent_usd"], abs=1e-6), one["case"]


def test_the_table_and_the_costs_are_what_the_rows_say(saved):
    for id in versions()[1]:
        passed = sum(one["result"] == "passed" for one in saved.rows if one["case"] == id)
        assert re.search(rf"^\| {id} \| .* \| {passed} of 2 \|", saved.report, re.M), id
    assert f"These {len(saved.rows)} plays cost ${sum(one['agent_usd'] + one['grader_usd'] for one in saved.rows):.4f}: " in saved.report


def test_the_headline_is_what_the_rows_say(saved):
    results = Counter(one["result"] for one in saved.rows)
    scored = results["passed"] + results["failed"]
    assert f"**{results['passed']} of {scored} plays passed: {100 * results['passed'] / scored:.1f}%.**" in saved.report
    assert results["error"] == len(saved.rows) - scored


def test_a_play_passed_only_if_nothing_was_wrong(saved):
    for one in saved.rows:
        refused = [graded["check"] for graded in one["graded"] if not graded["met"]]
        assert (one["result"] == "passed") == (not one["problems"] and not one["error"]), one["case"]
        assert set(refused) <= {problem["check"] for problem in one["problems"]}, one["case"]


def test_failures_and_errors_stand_apart(saved):
    failures, errors = saved.report.split("\n## What went wrong\n")[1].split("\n## What it costs\n")[0].split("\n## Errors\n")
    for result, part in (("failed", failures), ("error", errors)):
        assert [line for line in part.splitlines() if line.startswith("### ")] == [f"### {one['case']}, time {one['time']}" for one in saved.rows if one["result"] == result]

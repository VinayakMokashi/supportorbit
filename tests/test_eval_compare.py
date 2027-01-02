"""Two runs side by side. Is the gain real, and does the report refuse if the two cannot be compared?"""

import json
from itertools import combinations, product

import pytest

from evals import compare as module
from evals.compare import Change, compare, main, what_became_of, why_not, without
from supportorbit.config import ROOT

BASELINE = ROOT / "docs" / "evidence" / "27-error-analysis" / "baseline-corrected"


@pytest.fixture(autouse=True)
def nothing_changed_between_the_runs(monkeypatch):
    monkeypatch.setattr(module, "changed_files", lambda one, other: "")


def play(case, time, *wrong, result=""):
    problems = [{"place": "", "check": check, "why": "Because."} for check in wrong]
    numbers = {"seconds": [2.0], "stopped": [], "agent_usd": 0.001, "grader_usd": 0.002, "replies": ["Hello"]}
    return {"case": case, "title": f"About {case}", "time": time, "result": result or ("failed" if wrong else "passed"), "problems": problems} | numbers


def run(*rows, **more):
    about = {"cases": sorted({one["case"] for one in rows}), "times": 2, "commit": "aaa1111", "scoring_commit": "ccc3333"}
    return {"run": about | more, "rows": [*rows]}


def plays(**cases):
    """Such as E01="ok no": the first play has passed, and the second one has failed."""
    return run(*(play(case, time, *([] if word == "ok" else ["empathy"])) for case, words in cases.items() for time, word in enumerate(words.split(), 1)))


# --- better, or chance? -------------------------------------------------------


@pytest.mark.parametrize(
    "cases",
    [
        {"E01": (1, 2)},
        {"E01": (0, 2), "E02": (1, 2), "E03": (2, 2)},
        {"E01": (0, 2), "E02": (1, 2), "E03": (2, 1), "E04": (0, 0), "E05": (1, 1)},
        {"E01": (2, 0), "E02": (1, 0)},
    ],
)
def test_the_chance_is_the_share_of_all_ways_to_call_two_of_the_four_plays_after(cases):
    """Counted here one by one: every way to choose, in every case, which two plays came after the change."""
    change = Change({id: before for id, (before, _) in cases.items()}, {id: after for id, (_, after) in cases.items()}, times=2)
    ways = []
    for before, after in cases.values():
        four = [True] * (before + after) + [False] * (4 - before - after)
        ways.append([2 * sum(four[one] for one in chosen) - sum(four) for chosen in combinations(range(4), 2)])
    gains = [sum(one) for one in product(*ways)]
    assert change.chance() == pytest.approx(sum(gain >= change.gain for gain in gains) / len(gains))


@pytest.mark.parametrize(
    ("before", "after", "measurable"),
    [
        ([1, 1, 1, 1, 1], [2, 2, 2, 2, 2], True),  # 1 in 32
        ([1, 1, 1, 1], [2, 2, 2, 2], False),  # 1 in 16
        ([0, 0], [2, 2], True),  # 1 in 36
        ([1] * 6, [2] * 5 + [0], False),  # four more in all, but that is no rare luck
        ([2, 2, 2], [2, 2, 2], False),
        ([2] * 6, [1] * 6, False),  # worse is never better
    ],
)
def test_only_a_gain_that_chance_rarely_brings_counts(before, after, measurable):
    change = Change(dict(enumerate(before)), dict(enumerate(after)), times=2)
    assert change.is_measurable() is measurable


@pytest.mark.parametrize(
    ("before", "after", "word"),
    [(1, 2, "fixed"), (0, 2, "fixed"), (0, 1, "better"), (1, 1, "unchanged"), (2, 2, "unchanged"), (1, 0, "worse"), (2, 1, "broken"), (2, 0, "broken")],
)
def test_every_case_gets_a_word(before, after, word):
    assert what_became_of(before, after, times=2) == word


# --- the report ---------------------------------------------------------------


def test_the_report_names_the_gain_the_chance_and_each_case_that_is_not_perfect():
    text = compare(plays(E01="no no", E02="ok no", E03="ok ok", E04="ok ok", E05="ok no"), plays(E01="ok ok", E02="ok ok", E03="ok ok", E04="no ok", E05="no ok"))
    assert "| All checks | 6 of 10 (60.0%) | 8 of 10 (80.0%) | +2 plays, +20.0 points |" in text
    assert "| E01 | About E01 | 0 of 2 | 2 of 2 | fixed | `empathy` |  |" in text
    assert "| E04 | About E04 | 2 of 2 | 1 of 2 | broken |  | `empathy` |" in text
    assert "| E05 | About E05 | 1 of 2 | 1 of 2 | unchanged | `empathy` | `empathy` |" in text
    assert "| E03 |" not in text and "passed every time in both runs: E03." in text
    assert "Of the 5 cases, 2 are fixed, 1 is broken and 2 are unchanged." in text
    assert "**Not measurably better.**" in text
    assert "2 of the 5 cases passed once and failed once in the run before, and 2 in the run after." in text
    assert "The rounds of the run before had 4 and 2 plays that passed, and those of the run after 3 and 5." in text


@pytest.mark.parametrize(("check", "verdict"), [("empathy", "**Measurably better.**"), ("reply_excludes", "**Not measurably better.**")])
def test_the_result_without_the_late_checks_decides(check, verdict):
    """With all checks, both are a gain that chance brings once in 32 times."""
    names = [f"E0{number}" for number in range(1, 6)]
    before = run(*(play(id, time, *([check] if time == 1 else [])) for id in names for time in (1, 2)))
    after = run(*(play(id, time) for id in names for time in (1, 2)))
    assert verdict in compare(before, after, {(id, "reply_excludes") for id in names})


def test_a_check_that_came_late_does_not_decide():
    """The first play fails only that one, and the second one has another mistake as well."""
    before = run(play("E01", 1, "reply_excludes"), play("E01", 2, "reply_excludes", "empathy"))
    after = run(play("E01", 1), play("E01", 2))
    late = {("E01", "reply_excludes")}
    assert [one["result"] for one in without(before["rows"], late)] == ["passed", "failed"]
    text = compare(before, after, late)
    decides, with_all = [line for line in text.splitlines() if line.startswith("| ") and "points" in line]
    assert "Without `reply_excludes` in E01" in decides and "| 1 of 2 (50.0%) | 2 of 2 (100.0%) | +1 play, +50.0 points |" in decides
    assert "All checks" in with_all and "| 0 of 2 (0.0%) | 2 of 2 (100.0%) | +2 plays, +100.0 points |" in with_all
    assert "`reply_excludes`*" in text and "The rounds of the run before had 1 and 0 plays that passed" in text


def test_the_same_check_still_counts_in_another_case():
    [one] = without([play("E02", 1, "reply_excludes")], {("E01", "reply_excludes")})
    assert one["result"] == "failed"


def test_the_saved_baseline_has_the_numbers_that_step_28_is_judged_by(tmp_path, capsys):
    """Compared with itself, it is not better. Without the three checks of Step 27, it is 114 of 124, as the error analysis says."""
    late = ["E04:clear_next_steps", "E57:reply_excludes", "E62:reply_excludes"]
    main([str(BASELINE), str(BASELINE), "--without", *late, "--to", str(tmp_path / "report.md")])
    text = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "| 114 of 124 (91.9%) | 114 of 124 (91.9%) |" in text and "| 111 of 124 (89.5%) | 111 of 124 (89.5%) |" in text
    assert "**Not measurably better.**" in text and "Of the 62 cases, 62 are unchanged." in text
    assert "114 of 124" in capsys.readouterr().out


# --- two runs that cannot be compared -----------------------------------------


@pytest.mark.parametrize(
    ("other", "reason"),
    [
        (plays(E01="ok ok"), "other cases"),
        (run(play("E01", 1), play("E02", 1), times=1), "other cases"),
        (plays(E01="ok ok", E02="ok ok") | {"run": {"cases": ["E01", "E02"], "times": 2, "commit": "aaa1111", "scoring_commit": "ddd4444"}}, "scored by other code"),
        (run(play("E01", 1), play("E01", 2), play("E02", 1), play("E02", 2, result="error")), "no result: E02-2"),
        (run(play("E01", 1), play("E01", 2), play("E02", 1)), "no result: E02-2"),
        (run(*plays(E01="ok ok", E02="ok ok")["rows"], commit="aaa1111 with changes that are not committed"), "not committed"),
    ],
)
def test_it_says_why_two_runs_cannot_be_compared(other, reason):
    good = plays(E01="ok ok", E02="ok ok")
    assert why_not(good, good) == []
    assert reason in " ".join(why_not(good, other)) and reason in " ".join(why_not(other, good))


def test_it_refuses_if_the_past_or_the_way_to_play_has_changed(monkeypatch):
    monkeypatch.setattr(module, "changed_files", lambda one, other: "evals/play.py")
    good = plays(E01="ok ok")
    assert "evals/play.py" in " ".join(why_not(good, good))


def test_it_asks_git_what_has_changed(monkeypatch):
    """Between Step 26, when the baseline was played, and Step 27, only checks have changed."""
    monkeypatch.undo()
    assert module.changed_files("step-26", "step-27") == ""
    assert {"evals/play.py", "evals/server_days_ago.py"} <= set(module.changed_files("step-24", "step-26").split(", "))
    assert "data/synthetic/orders.json" in module.changed_files("step-03", "step-04")
    assert "no-such-commit" in module.changed_files("no-such-commit", "step-26")


def test_without_a_reason_to_trust_it_nothing_is_written(tmp_path):
    for name, one in (("before", plays(E01="ok ok")), ("after", plays(E02="ok ok"))):
        (tmp_path / name).mkdir()
        (tmp_path / name / "rows.json").write_text(json.dumps(one), encoding="utf-8")
    with pytest.raises(SystemExit, match="other cases"):
        main([str(tmp_path / "before"), str(tmp_path / "after"), "--to", str(tmp_path / "report.md")])
    assert not (tmp_path / "report.md").exists()


@pytest.mark.parametrize("words", ["E04", "E04:no_such_check", "E99:empathy"])
def test_a_typo_in_a_check_is_noticed(words, capsys):
    """Otherwise, the check would quietly count after all."""
    with pytest.raises(SystemExit):
        main([str(BASELINE), str(BASELINE), "--without", words])
    assert words in capsys.readouterr().err

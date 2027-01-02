"""A run can be stopped, go on, grow and be scored again. Here nothing is really played, and nothing costs money."""

import json
import re
from types import SimpleNamespace

import pytest

from evals import run as module
from evals import versions
from evals.run import main, run, story_of
from evals.schema import load_cases
from supportorbit.kb.index import IndexNotReady
from tests.fakes import verdict
from tests.played import case, record, session, turn, visit

KIND = case(judge=["empathy"])
BRIEF = case(id="E02", reply_includes=["sorry"])


@pytest.fixture
def start(monkeypatch, tmp_path, grader):
    """Starts a run in `start.folder`. `start.played` lists what was played, and `start.replies` says with which reply."""

    def play_all(plays, index, llm, folder, save, at_once):
        for one, time in plays:
            start.played.append(f"{one.id}-{time}")
            reply = start.replies.get(f"{one.id}-{time}", "I'm sorry.")
            if isinstance(reply, BaseException):
                raise reply
            turns = [turn(reply, said=message.say) for message in one.sessions[0].turns]
            save(record(visit(*turns), case=one.id, time=time, error="Busy." if reply == "busy" else ""))

    def start(*cases, times=1):
        start.played.clear()
        files.update({one.id: one for one in cases})
        rows = run(tmp_path / "run", [*cases], times, start.index, grader)
        return {f"{one['case']}-{one['time']}": one["result"] for one in rows}

    files = {}
    monkeypatch.setattr(module, "play_all", play_all)
    monkeypatch.setattr(module, "load_cases", lambda: [*files.values()])
    start.folder, start.played, start.replies, start.index = tmp_path / "run", [], {}, SimpleNamespace(version="1")
    return start


def questions_asked(grader):
    return [len(batch) for batch in grader.batches.handed_in.values()]


def test_every_case_is_played_as_often_as_we_want_and_everything_is_kept(start, grader):
    assert start(KIND, BRIEF, times=2) == {"E01-1": "passed", "E02-1": "passed", "E01-2": "passed", "E02-2": "passed"}
    assert start.played == ["E01-1", "E02-1", "E01-2", "E02-2"], "first each of them once"
    assert {file.relative_to(start.folder).as_posix() for file in start.folder.rglob("*.*")} == {
        *("run.json", "articles.json", "verdicts.jsonl", "rows.json", "report.md"),
        *("plays/E01-1.json", "plays/E01-2.json", "plays/E02-1.json", "plays/E02-2.json"),
    }
    about = json.loads((start.folder / "run.json").read_text(encoding="utf-8"))
    assert (about["cases"], about["times"], about["agent"], about["grader"]) == (
        ["E01", "E02"],
        2,
        "claude-haiku-5-5 with high effort",
        "claude-sonnet-5-6 with low effort",
    )
    assert json.loads((start.folder / "rows.json").read_text(encoding="utf-8"))["summary"]["passed"] == 4
    assert "**4 of 4 plays passed: 100.0%.**" in (start.folder / "report.md").read_text(encoding="utf-8")
    assert "KB-01" in json.loads((start.folder / "articles.json").read_text(encoding="utf-8"))


def test_what_is_there_already_is_not_done_again(start, grader):
    start(KIND, BRIEF)
    assert start(KIND, BRIEF) == {"E01-1": "passed", "E02-1": "passed"}
    assert start.played == [] and questions_asked(grader) == [1]


def test_a_run_that_was_stopped_goes_on(start):
    start.replies["E02-1"] = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        start(KIND, BRIEF)
    assert start.played == ["E01-1", "E02-1"]
    start.replies.clear()
    assert start(KIND, BRIEF) == {"E01-1": "passed", "E02-1": "passed"}
    assert start.played == ["E02-1"]


def test_cases_and_times_can_be_added_later(start):
    start(KIND)
    assert start(BRIEF, times=2) == {"E01-1": "passed", "E02-1": "passed", "E01-2": "passed", "E02-2": "passed"}
    assert start.played == ["E02-1", "E01-2", "E02-2"]


def test_what_is_there_stays_even_if_the_next_start_asks_for_less(start):
    start(KIND, BRIEF, times=2)
    assert len(start(KIND)) == 4 and start.played == []


def test_an_outage_is_played_again_and_a_wrong_answer_is_not(start, grader):
    start.replies |= {"E01-1": "busy", "E02-1": "No."}
    assert start(KIND, BRIEF) == {"E01-1": "error", "E02-1": "failed"}
    assert questions_asked(grader) == [], "the grader has nothing to say about an outage"
    start.replies.clear()
    assert start(KIND, BRIEF) == {"E01-1": "passed", "E02-1": "failed"}
    assert start.played == ["E01-1"] and questions_asked(grader) == [1]


def test_after_a_change_in_a_check_the_same_plays_are_scored_again(start, grader):
    """A mistake in a check must not cost a new run. Only the question that is new goes to the grader."""
    start.replies["E01-1"] = "No."
    assert start(KIND) == {"E01-1": "passed"}
    assert start(case(judge=["empathy", "grounded"], reply_includes=["sorry"])) == {"E01-1": "failed"}
    assert start.played == [] and questions_asked(grader) == [1, 1]


def test_after_a_change_in_what_the_customer_says_the_case_is_played_again(start):
    start(KIND, BRIEF)
    assert start(case(session("Hello!"), judge=["empathy"]), BRIEF) == {"E01-1": "passed", "E02-1": "passed"}
    assert start.played == ["E01-1"]


@pytest.mark.parametrize(
    ("other", "same"),
    [
        (case(tickets_created=0), True),
        (case(session("Hello", "And?")), False),
        (case(session("Hello", channel="email")), False),
        (case(session("Hello", **{"from": "priya"})), False),
        (case(session("Hello", days_ago=1)), False),
        (case(replays="V-01"), False),
        (case(lookup_fails="down"), False),
    ],
)
def test_the_story_is_what_the_customer_does_and_not_what_we_check(other, same):
    assert (story_of(other) == story_of(case())) is same


def test_the_plays_that_we_have_can_still_be_scored():
    """Each of them is kept with the mark of its story. If all marks changed, every play would have to be paid for once more."""
    assert story_of(case()) == "a61ee9575fb69eda66bbd633c2854b880c0ed09ec08fecaea359c2d694e669d6"


@pytest.mark.parametrize("what", ["our code", "the help articles", "the made-up data"])
def test_plays_of_a_changed_agent_do_not_get_into_an_old_run(start, monkeypatch, tmp_path, capsys, what):
    """Otherwise the report would mix two agents. What is there can still be scored again."""
    start(KIND)
    if what == "our code":
        monkeypatch.setattr(module, "CODE", "another prompt")
    elif what == "the help articles":
        start.index.version = "2"
    else:
        monkeypatch.setattr(module, "ROOT", tmp_path)
    assert start(KIND, BRIEF, times=2) == {"E01-1": "passed"}
    assert start.played == [] and "Missing plays: 3. They stay out" in capsys.readouterr().out
    assert "Plays without a result: 3." in (start.folder / "report.md").read_text(encoding="utf-8")


def test_a_run_says_if_its_cases_are_a_frozen_version(start, monkeypatch):
    monkeypatch.setattr(versions, "versions", lambda: {7: {"E01": versions.mark(KIND)}})
    found = []
    for cases in ([KIND], [KIND, BRIEF], [KIND]):  # the last start names only one of them, but the run still has both
        start(*cases)
        about, words = (json.loads((start.folder / "run.json").read_text(encoding="utf-8")), (start.folder / "report.md").read_text(encoding="utf-8"))
        found.append((about["version"], re.findall("The cases: .*", words)))
    assert found == [(7, ["The cases: version 7 of the eval set."]), (None, []), (None, [])]


def test_it_keeps_which_code_played_and_which_scored(start, monkeypatch):
    """A corrected check counts for old plays as well. So two runs can be compared only if the same code has scored them."""
    for one in ("first", "second"):
        monkeypatch.setattr(module, "commit", lambda one=one: one)
        start(KIND)
    about = json.loads((start.folder / "run.json").read_text(encoding="utf-8"))
    assert (about["commit"], about["scoring_commit"]) == ("first", "second")
    assert "The code: commit first. The scoring: commit second." in (start.folder / "report.md").read_text(encoding="utf-8")


def test_an_old_play_is_judged_with_the_articles_of_its_own_day(start, grader, monkeypatch):
    start.replies["E01-1"] = "Open Reports [KB-01]."
    start(case(judge=["grounded"]))
    monkeypatch.setattr(module, "articles_now", lambda: {"KB-01": "All of it is new."})
    start(case(judge=["grounded", "empathy"]))
    first, second = ([request["params"]["messages"][0]["content"] for request in batch] for batch in grader.batches.handed_in.values())
    assert "KB-01: " in first[0] and "`empathy`" in second[0] and len(second) == 1, "what it was asked about the article is still the same"


def test_a_play_of_another_story_is_not_scored(start):
    """It cannot be played again either, because the agent has changed."""
    start(KIND, BRIEF)
    start.index.version = "2"
    assert start(case(session("Hello!"), judge=["empathy"]), BRIEF) == {"E02-1": "passed"}


def test_half_a_file_is_named_so_that_somebody_can_delete_it(start):
    start(KIND, BRIEF)
    broken = start.folder / "plays" / "E01-1.json"
    broken.write_text(broken.read_text(encoding="utf-8")[:200], encoding="utf-8")
    with pytest.raises(RuntimeError, match=r"Something is missing in .*E01-1\.json"):
        start(KIND, BRIEF)
    broken.unlink()
    assert start(KIND, BRIEF) == {"E01-1": "passed", "E02-1": "passed"} and start.played == ["E01-1"]


def test_a_play_that_the_grader_did_not_judge_is_an_error(start, grader):
    grader.says = lambda request: "expired"
    assert start(KIND) == {"E01-1": "error"}
    grader.says = lambda request: verdict(False)
    assert start(KIND) == {"E01-1": "failed"}
    assert start.played == []


# --- the command --------------------------------------------------------------


def test_a_case_that_does_not_exist_is_refused(capsys):
    with pytest.raises(SystemExit):
        main(["E01", "E999"])
    assert "There is no case E999." in capsys.readouterr().err


@pytest.fixture
def command(monkeypatch, tmp_path):
    """Runs the command, and returns what it wants to have played."""
    wanted = []
    monkeypatch.setattr(module, "FOLDER", tmp_path / "evals")
    monkeypatch.setattr(module, "open_index", lambda: SimpleNamespace(search=lambda text: []))
    monkeypatch.setattr(module, "run", lambda folder, cases, times, index, llm, now, at_once: wanted.append((folder, [one.id for one in cases], times, now, at_once)) or [])
    return lambda *words: main([*words]) or wanted.pop()


def test_without_anything_it_plays_every_case_twice_in_a_new_folder(command, tmp_path):
    folder, cases, times, now, at_once = command()
    assert folder.parent == tmp_path / "evals" and not folder.exists()
    assert (cases[0], cases[-1] >= "E52", times, now, at_once) == ("E01", True, 2, False, 4)


def test_it_does_what_the_words_say(command, tmp_path):
    assert command("E05", "E01", "--times", "1", "--folder", str(tmp_path / "mine"), "--now", "--at-once", "2") == (tmp_path / "mine", ["E05", "E01"], 1, True, 2)


def test_a_frozen_version_stands_for_its_cases(command, tmp_path, monkeypatch, capsys):
    """If one of them has changed since, it says so before anything is played."""
    first, second = (versions.mark(one) for one in load_cases()[:2])
    monkeypatch.setattr(versions, "FILE", tmp_path / "versions.yaml")
    versions.FILE.write_text(f'1:\n  E01: "{first}"\n  E02: "{second}"\n2:\n  E01: "{first}"\n  E02: "{first}"\n', encoding="utf-8")
    assert command("--version", "1", "--folder", str(tmp_path / "baseline"))[1:3] == (["E01", "E02"], 2)
    assert command("E07", "--version", "1")[1] == ["E07", "E01", "E02"]
    for number, problem in (("2", "Not as they were in version 2: E02. "), ("3", "invalid choice: 3")):
        with pytest.raises(SystemExit):
            command("--version", number)
        assert problem in capsys.readouterr().err


def test_a_run_that_goes_on_keeps_its_cases_and_times(command, tmp_path):
    (tmp_path / "run.json").write_text(json.dumps({"cases": ["E07", "E08"], "times": 2}), encoding="utf-8")
    assert command("--folder", str(tmp_path))[1:3] == (["E07", "E08"], 2)


def test_a_typo_in_the_folder_does_not_start_a_run_of_everything(command, tmp_path, capsys):
    with pytest.raises(SystemExit):
        command("--folder", str(tmp_path / "smok"))
    assert "that could go on. For a new one, name its cases." in capsys.readouterr().err


def test_if_something_is_missing_it_says_how_to_go_on(monkeypatch, tmp_path):
    def no_index():
        raise IndexNotReady("Run: uv run supportorbit ingest")

    monkeypatch.setattr(module, "open_index", no_index)
    folder = tmp_path / "my run"
    with pytest.raises(SystemExit, match="^Run: uv run supportorbit ingest$"):  # nothing has begun, so nothing can go on
        main(["E01", "--folder", str(folder)])
    folder.mkdir()
    (folder / "run.json").write_text('{"cases": ["E01"], "times": 1}', encoding="utf-8")
    with pytest.raises(SystemExit) as stopped:
        main(["--folder", str(folder)])
    assert str(stopped.value).endswith(f'To go on: uv run python -m evals.run --folder "{folder}"'), "with a space in it, the folder needs quotes"

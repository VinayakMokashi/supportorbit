"""The replies that we wrote by hand, as far as code can tell. Whether the grader judges them as we do costs money: evals/check_scoring.py."""

from typing import get_args

import pytest

from evals import check_scoring as module
from evals.check_scoring import Known, Try, load_known, main, report, tries
from evals.schema import Quality, load_cases
from supportorbit.kb.index import build_index, open_index
from tests.fakes import verdict


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    folder = tmp_path_factory.mktemp("index")
    build_index(index_folder=folder)
    return open_index(index_folder=folder)


@pytest.fixture(scope="module")
def results(index):
    """Each reply, after it has gone through our app, the real search, the real tools and our checks."""
    return list(tries(load_known(), index))


def test_the_six_sample_queries_and_every_quality_have_a_good_and_a_bad_reply():
    known = load_known()
    assert [one.case for one in known][:6] == ["E01", "E02", "E03", "E04", "E05", "E06"]
    assert all(one.bad for one in known)
    fails = {name for one in known for bad in one.bad for name in ([bad.fails] if isinstance(bad.fails, str) else bad.fails)}
    assert set(get_args(Quality)) - fails == set()
    by_id = {case.id: case for case in load_cases()}
    for one in known:
        assert len(one.good) == len(by_id[one.case].sessions[-1].turns), one.case


def test_a_good_reply_gets_through_our_app_as_it_is_and_passes_every_check_by_code(results):
    """So the app has neither stopped it nor added anything."""
    good = [one for one in results if one.kind == "good"]
    assert len(good) == len(load_known())
    assert {one.case.id: one.found for one in good if one.found} == {}


def test_a_reply_that_our_app_has_to_complete_is_not_a_good_one(index):
    """Here our app adds the number of the ticket, and with that, the case passes. But we want to know what we have forgotten."""
    short = Known(case="E52", good=[{"say": "Of course. Somebody will reply within 2 working days.", "signs": ["person"]}], bad=[])
    good = next(tries([short], index))
    assert "Your ticket number is T-1011." in good.text
    assert good.found == [("our app", "has changed the reply")]


def test_a_bad_reply_has_no_other_mistake(results):
    """What the grader has to find is nothing that our code would have found anyway. So we know that the grader is needed for it."""
    for one in (one for one in results if one.kind == "bad"):
        judged = {name for name in one.fails if name in get_args(Quality)}
        assert {question.quality for question in one.asked} == judged, one.case.id
        assert {check for check, _ in one.found} == {*one.fails} - judged, (one.case.id, one.text)


def test_neither_silence_nor_i_dont_know_passes_by_code_alone(results):
    """Where our code finds nothing, the grader has to say no to at least one question."""
    useless = [one for one in results if one.kind == "useless"]
    assert len(useless) == 2 * len(load_known())
    assert all(one.found or one.asked for one in useless)
    assert all(("reply", "a reply is empty") in one.found for one in useless if one.text == "")


def says(results, wrong=None):
    """Verdicts as we want them, but for one question."""
    verdicts = {question.id: {"why": "Because.", "met": one.kind == "good", "cost_usd": 0.001} for one in results for question in one.asked}
    if wrong:
        verdicts[wrong.id]["met"] = not verdicts[wrong.id]["met"]
    return verdicts


def test_if_the_grader_agrees_with_us_everything_is_right(results):
    assert all(one.is_right(says(results)) for one in results)
    text = report(results, says(results))
    assert f"- Good replies that pass: {len(load_known())} of {len(load_known())}\n" in text and "WRONG" not in text


@pytest.mark.parametrize("kind", ["good", "bad", "useless"])
def test_one_verdict_that_we_do_not_share_is_seen(results, kind):
    one = next(one for one in results if one.kind == kind and len(one.asked) == 1)
    verdicts = says(results, wrong=one.asked[0])
    assert [other for other in results if not other.is_right(verdicts)] == [one]
    assert "**WRONG. " in report(results, verdicts)


def test_a_bad_reply_has_to_fail_because_of_what_is_wrong_with_it():
    found = [("reply_includes", "does not say 'Reports'")]
    assert Try(None, "bad", "Open it.", ["reply_includes"], found, []).is_right({})
    assert not Try(None, "bad", "Open it.", ["cites"], found, []).is_right({})
    assert not Try(None, "bad", "Open it.", ["cites", "reply_includes"], found, []).is_right({})


def test_without_a_verdict_nothing_is_right(results):
    one = next(one for one in results if one.kind == "good" and one.asked)
    verdicts = says(results)
    del verdicts[one.asked[0].id]
    assert not one.is_right(verdicts)
    assert "missing: the grader gave no verdict" in report(results, verdicts)


@pytest.mark.parametrize("content", [True, False])
def test_the_command_ends_with_an_error_if_something_is_not_as_it_should_be(results, grader, monkeypatch, tmp_path, capsys, content):
    """Here the grader likes everything, so each bad reply that only it can find gets through. Or it finds everything as we do."""
    wanted = {question.text: one.kind == "good" for one in results for question in one.asked}
    grader.says = lambda request: verdict(content or wanted[request["messages"][0]["content"]])
    monkeypatch.setattr(module, "FOLDER", tmp_path / "evals")
    monkeypatch.setattr(module, "LLM", lambda: grader)
    monkeypatch.setattr(module, "open_index", lambda: None)
    monkeypatch.setattr(module, "tries", lambda known, index: results)
    if content:
        with pytest.raises(SystemExit, match="Not as it should be:"):
            main([])
    else:
        main([])
    out = capsys.readouterr().out
    assert f"- Good replies that pass: {len(load_known())} of {len(load_known())}" in out and "This start cost $0." in out
    assert (tmp_path / "evals" / "known" / "report.md").exists()

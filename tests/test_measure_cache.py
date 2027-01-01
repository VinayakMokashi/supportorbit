"""The script that measures the cache. Its page must not say anything that the numbers do not say."""

import csv
import re
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta

import pytest
import yaml

from scripts import measure_cache
from scripts.measure_cache import ASKED_BEFORE, PARTS, QUESTIONS, ask_again, main, measure, page, read, spread, watching
from supportorbit.config import ROOT
from supportorbit.kb.answer import INTRO
from tests.fakes import reply

GENERAL = {"general": True}
EVIDENCE = ROOT / "docs" / "evidence" / "21-cache-measurement"


def run(question, asked, cache, total, **parts):
    times = dict.fromkeys(PARTS, 0) | parts | {"total": total}
    return {"started": "2027-01-02 08:00:00", "round": 1, "question": question, "asked": asked, "cache": cache} | {f"{part}_ms": str(time) for part, time in times.items()}


def old_question(conversation, days_ago, question, answer, searches=1, saved=0):
    return {"conversation": conversation, "days_ago": days_ago, "question": question, "answer": answer, "searches": str(searches), "searches_saved": str(saved)}


# --- what it measures ---------------------------------------------------------


@pytest.fixture
def few(desk, monkeypatch):
    """Two questions instead of ten, and a clock that shows today, because the made-up past counts from there."""
    monkeypatch.setattr(measure_cache, "QUESTIONS", QUESTIONS[:2])
    desk.clock.now = datetime.now(UTC)
    return desk


def test_each_question_is_asked_without_and_with_the_cache(few, tmp_path):
    few.model.signs = [GENERAL] * 8
    few.says(*[reply("Open Reports.")] * 4)
    rows = list(measure(few, tmp_path, rounds=2))
    assert [(row["round"], row["question"], row["asked"], row["cache"]) for row in rows] == [
        (turn, question, asked, cache) for turn in (1, 2) for question in QUESTIONS[:2] for asked, cache in (("first", "miss"), ("again", "hit"))
    ]
    assert [len(few.memory.conversations(f"unverified: reader{number}@example.com", "test")) for number in range(1, 9)] == [1] * 8, "somebody else each time"
    for row in rows:
        took = {part: row[f"{part}_ms"] for part in PARTS}
        assert took["total"] == pytest.approx(sum(took.values()) - took["total"], abs=0.5), "nothing is counted twice, and nothing is left out"
        assert took["input_check"] > 0 and took["output_check"] > 0 and took["cache"] > 0 and took["other"] >= 0
        assert took["answer"] > 0 if row["asked"] == "first" else took["answer"] == took["embedding"] == took["search"] == 0, "nothing is searched or written again"


def test_every_part_gets_its_own_time(desk, monkeypatch):
    """Each part takes another time here, so none of them can be mistaken for another one."""
    now = [0.0]
    monkeypatch.setattr(measure_cache.time, "perf_counter", lambda: now[0])

    def takes(seconds, function):
        def slow(*args, **options):
            now[0] += seconds
            return function(*args, **options)

        return slow

    from supportorbit.cache import Cache
    from supportorbit.kb import index

    calls, create = iter((1, 2, 4)), desk.model.create  # the input check, the answer and the output check
    desk.model.create = lambda **request: takes(next(calls), create)(**request)
    monkeypatch.setattr(index, "embed", takes(0.02, index.embed))
    monkeypatch.setattr(index.Index, "search", takes(0.003, index.Index.search))
    monkeypatch.setattr(Cache, "_run", takes(0.0001, Cache._run))
    desk.model.signs = [GENERAL]
    desk.says(reply("Open Reports."))
    answer, took, searches = measure_cache.timed_reply(desk.open("chat", "hannah"), "How do I export my data?")
    assert (answer.cache, searches) == ("miss", [False])
    assert took == {"input_check_ms": 1000, "embedding_ms": 40, "search_ms": 3, "answer_ms": 2000, "output_check_ms": 4000, "cache_ms": 0.4, "other_ms": 0, "total_ms": 7043.4}


def test_afterwards_our_app_is_as_it_was_before():
    from supportorbit.cache import Cache
    from supportorbit.kb import index
    from supportorbit.llm import LLM

    before = LLM.create, index.embed, index.Index.search, Cache.get, Cache._run
    with pytest.raises(ZeroDivisionError), watching():
        assert LLM.create is not before[0]
        raise ZeroDivisionError
    assert before == (LLM.create, index.embed, index.Index.search, Cache.get, Cache._run)


def test_the_old_questions_are_asked_again_on_one_day(few, tmp_path):
    few.model.signs = [GENERAL] * 3 + [{}, GENERAL]
    few.says(*[reply(f"Answer {number}.") for number in range(4)])
    rows = list(ask_again(few, tmp_path))
    assert [(row["conversation"], row["days_ago"], row["answer"], row["searches"], row["searches_saved"]) for row in rows] == [
        ("V-02", 41, "miss", 1, 0),
        ("V-07", 5, "miss", 1, 0),
        ("V-08", 3, "miss", 1, 0),
        ("V-08", 3, "none", 2, 0),  # a second question in the same conversation, so our app also searches for both together
        ("V-09", 2, "hit", 1, 1),
    ]
    assert rows[1]["question"] == "How do I export my data to CSV?" and rows[4]["question"] == "how do i export my data to csv"


def test_nobody_has_a_past_that_came_later(few, tmp_path):
    """Lena made a complaint only after her question about the logo. Aisha asked about a double payment before."""
    few.model.signs = [{}] * 5
    few.says(*[reply("Yes.")] * 5)
    list(ask_again(few, tmp_path))
    known = [request["messages"][0]["content"].partition(INTRO)[0] for request in few.model.requests]
    assert ["the first conversation that we have on record" in text for text in known] == [True, True, False, False, True]
    assert "T-1003" in known[2] and "yearly" not in known[2], "only the double payment, and not the question itself"


def test_we_only_ask_general_questions():
    known = yaml.safe_load((ROOT / "evals" / "input_check.yaml").read_text(encoding="utf-8"))
    assert set(QUESTIONS) <= {message["message"] for message in known if message.get("general")}


def test_every_result_is_saved_at_once(few, monkeypatch, tmp_path):
    """They cost money. So if something fails later, those from before are still there."""
    few.model.signs = [GENERAL] * 7
    few.says(*[reply("Yes.")] * 5, RuntimeError("no internet"))
    monkeypatch.setattr(measure_cache, "open_desk", lambda *files: nullcontext(few))
    with pytest.raises(RuntimeError, match="no internet"):
        main([str(tmp_path / "out")])
    assert (len(read(tmp_path / "out" / "replay.csv")), len(read(tmp_path / "out" / "runs.csv"))) == (5, 2)


def test_one_can_choose_how_many_rounds(few, monkeypatch, tmp_path, capsys):
    few.model.signs = [GENERAL] * 9
    few.says(*[reply("Yes.")] * 9)
    monkeypatch.setattr(measure_cache, "open_desk", lambda *files: nullcontext(few))
    main([str(tmp_path), "--rounds", "1"])
    rows = read(tmp_path / "runs.csv")
    assert [row["round"] for row in rows] == ["1"] * 4 and "Cost: $" in capsys.readouterr().out
    assert abs(datetime.fromisoformat(rows[0]["started"] + "+00:00") - datetime.now(UTC)) < timedelta(minutes=5), "the time is in UTC"
    assert (tmp_path / "results.md").read_text(encoding="utf-8") == page(rows, read(tmp_path / "replay.csv"))


# --- what the page says -------------------------------------------------------

RUNS = [
    run("How?", "first", "miss", 6000, answer=4000, embedding=20),
    run("How?", "again", "hit", 2000),
    run("What?", "first", "miss", 9000, answer=7000, embedding=10),
    run("What?", "again", "hit", 3000),
    run("Why?", "first", "miss", 4000, answer=2000, embedding=60),
    run("Why?", "again", "hit", 1000),
]
OLD = [old_question("V-02", 41, "Logo?", "miss"), old_question("V-07", 5, "Export?", "miss"), old_question("V-09", 2, "export", "hit", saved=1)]


def test_the_page_compares_the_medians():
    text = page(RUNS, OLD)
    assert "**Without the cache, an answer takes 6.0 s. With the cache, it takes 2.0 s. That is 4.0 s less, or 67%.**" in text
    assert "| Without the cache (3 runs) | With the cache (3 runs) |" in text
    assert "| Turning the question into numbers (embedding) | 20 ms (10 ms to 60 ms) | - |" in text
    assert "| Writing the answer, by the model | 4.0 s (2.0 s to 7.0 s) | - |" in text
    assert "| **All of it** | 6.0 s (4.0 s to 9.0 s) | 2.0 s (1.0 s to 3.0 s) |" in text
    assert "| What? | 9.0 s | 3.0 s |" in text
    assert "Of the 3 questions that were asked again, 3 got the answer out of the cache." in text and "not in the table" not in text


def test_the_page_rounds_only_at_the_end():
    """5.2 and 1.8 would be 3.4 apart, but these two are not."""
    text = page([run("How?", "first", "miss", 5244), run("How?", "again", "hit", 1756)], OLD)
    assert "**Without the cache, an answer takes 5.2 s. With the cache, it takes 1.8 s. That is 3.5 s less, or 67%.**" in text


def test_the_page_can_also_say_that_the_cache_does_not_work():
    text = page([run("How?", "first", "miss", 6000), run("How?", "again", "miss", 6000)], OLD)
    assert "no answer came out of the cache" in text and "| **All of it** | 6.0 s (6.0 s to 6.0 s) | - |" in text
    assert "Of the 1 questions that were asked again, 0 got the answer out of the cache." in text


def test_the_page_says_if_a_question_did_not_take_the_short_way():
    text = page([*RUNS, run("Who?", "first", "none", 99000), run("Who?", "again", "none", 99000)], OLD)
    assert "Of the 4 questions that were asked again, 3 got the answer out of the cache." in text
    assert "2 of the 8 runs are not in the table" in text and "| Who? | - | - |" in text and "99.0 s" not in text


@pytest.mark.parametrize(("day", "real"), [(2, 0), (5, 1)])
def test_the_page_says_what_the_real_days_would_have_given(day, real):
    """Two customers ask the same. That is only a hit if it happens on the same day."""
    text = page(RUNS, [*OLD[:2], {**OLD[2], "days_ago": day}])
    assert "So 1 of 3 answers came out of the cache, and 1 of 3 searches." in text
    assert f"so with the real days it would have been {real} of 3 answers." in text


def test_an_answer_that_was_not_kept_would_not_have_helped_anybody():
    text = page(RUNS, [old_question("V-07", 2, "Export?", "none"), old_question("V-02", 3, "export", "miss"), old_question("V-09", 2, "export", "hit", saved=1)])
    assert "so with the real days it would have been 0 of 3 answers." in text


@pytest.mark.parametrize(
    ("times", "text"),
    [
        ([1000, 1200, 30000], "1.2 s (1.0 s to 30.0 s)"),  # a single slow run does not move the median
        ([99.4, 10, 100], "99 ms (10 ms to 0.1 s)"),
        ([0.2, 5.94], "3.1 ms (0.2 ms to 5.9 ms)"),
        ([0, 0], "-"),
    ],
)
def test_times_are_short_and_right(times, text):
    assert spread(times) == text


def test_the_page_in_the_repo_says_what_the_files_beside_it_say():
    assert (EVIDENCE / "results.md").read_text(encoding="utf-8") == page(read(EVIDENCE / "runs.csv"), read(EVIDENCE / "replay.csv"))


def test_the_page_can_be_written_again_for_free(tmp_path, monkeypatch):
    monkeypatch.setattr(measure_cache, "open_desk", None)
    for name in ("runs.csv", "replay.csv"):
        (tmp_path / name).write_bytes((EVIDENCE / name).read_bytes())
    main([str(tmp_path), "--page"])
    assert (tmp_path / "results.md").read_bytes() == (EVIDENCE / "results.md").read_bytes()


def test_every_run_is_in_the_file():
    with (EVIDENCE / "runs.csv").open(encoding="utf-8") as opened:
        rows = list(csv.DictReader(opened))
    assert {(row["question"], row["asked"]) for row in rows} == {(question, asked) for question in QUESTIONS for asked in ("first", "again")}
    assert all(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", row["started"]) for row in rows)
    assert {row["conversation"] for row in read(EVIDENCE / "replay.csv")} == set(ASKED_BEFORE)

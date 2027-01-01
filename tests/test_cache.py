"""What is kept for a question, for how long, and when two questions are the same one."""

import sqlite3

import pytest

from supportorbit.cache import Cache, fingerprint, same


@pytest.fixture
def file(tmp_path):
    return tmp_path / "cache.db"


def rows(file) -> int:
    with sqlite3.connect(file) as db:
        [number] = db.execute("SELECT count(*) FROM cache").fetchone()
    db.close()
    return number


def test_what_was_put_in_comes_out_again_even_after_a_restart(file):
    assert Cache(file).get("today", "search", "how?", 5) is None
    Cache(file).put("today", "search", "how?", 5, value=[["KB-01.1", 0.1234567890123]])
    assert Cache(file).get("today", "search", "how?", 5) == [["KB-01.1", 0.1234567890123]]
    Cache(file).put("today", "search", "how?", 5, value=[])
    assert Cache(file).get("today", "search", "how?", 5) == [], "nothing found is an answer, too"


@pytest.mark.parametrize("other", [("answer", "how?", 5), ("search", "how", 5), ("search", "how?", 7), ("search", "how?"), ("search", "how?5")])
def test_another_question_has_an_entry_of_its_own(file, other):
    cache = Cache(file)
    cache.put("today", "search", "how?", 5, value="this")
    assert cache.get("today", *other) is None
    cache.put("today", *other, value="that")
    assert [cache.get("today", "search", "how?", 5), cache.get("today", *other)] == ["this", "that"]


def test_an_entry_counts_only_for_what_it_was_made_with(file):
    """The day, the articles or the instructions have changed."""
    cache = Cache(file)
    cache.put("today", "answer", "how?", value="Like this.")
    cache.put("today", "answer", "where?", value="Here.")
    assert cache.get("tomorrow", "answer", "how?") is None
    assert rows(file) == 2
    cache.put("tomorrow", "answer", "how?", value="Like that.")
    assert rows(file) == 1, "the old ones do not pile up"
    assert cache.get("tomorrow", "answer", "how?") == "Like that."


def test_an_entry_can_be_forgotten(file):
    cache = Cache(file)
    for question in ("how?", "where?"):
        cache.put("today", "answer", question, value="Here.")
    cache.forget("answer", "how?")
    assert [cache.get("today", "answer", question) for question in ("how?", "where?")] == [None, "Here."]


def test_the_file_does_not_say_what_somebody_asked(file):
    Cache(file).put("today", "search", "i am ill, can i pay later?", 5, value=[])
    assert b"ill" not in file.read_bytes() and fingerprint("i am ill, can i pay later?", 5).encode() in file.read_bytes()


def test_a_broken_file_costs_nobody_their_answer(file, caplog):
    file.write_text("This is no database. " * 100, encoding="utf-8")
    cache = Cache(file)
    cache.put("today", "answer", "how?", value="Here.")
    cache.forget("answer", "how?")
    assert cache.get("today", "answer", "how?") is None
    assert caplog.messages == ["The cache does not work, so we go on without it. file is not a database"] * 3


# --- when two questions are the same one --------------------------------------


@pytest.mark.parametrize(
    "other",
    ["HOW DO I EXPORT?\nAnd where?", "  How  do I\texport? \n\n And where?\n", "how do i export?\r\nand where?", "how do I export?\nand where", "How do I export?\nAnd where?!"],
)
def test_capitals_spaces_and_the_signs_at_the_end_do_not_matter(other):
    assert same(other) == same("How do I export?\nAnd where?")


TWO_QUESTIONS = "What do 5 clients cost in the Team plan each month? And seats, one by one?"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param("5", "15", id="another number"),
        pytest.param("one by", "two by", id="another word"),
        pytest.param("month?", "month", id="no question mark in the middle"),
        pytest.param("seats,", "seats", id="no comma"),
        pytest.param("? And", "?\nAnd", id="a new line"),
        pytest.param("one?", "one? Tom", id="something more at the end"),
    ],
)
def test_everything_else_does(old, new):
    assert TWO_QUESTIONS.count(old) == 1
    assert same(TWO_QUESTIONS.replace(old, new)) != same(TWO_QUESTIONS)

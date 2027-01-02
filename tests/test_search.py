"""Questions in, help articles out."""

import chromadb
import numpy as np
import pytest

from evals.schema import load_cases
from scripts import measure_search
from scripts.measure_search import Result, ask_all, report
from supportorbit.cache import same
from supportorbit.kb.answer import CHUNKS
from supportorbit.kb.articles import FOLDER, load_articles
from supportorbit.kb.chunks import Chunk
from supportorbit.kb.index import ADDED, Hit, Index, IndexNotReady, build_index, open_index, pieces_of, read_chunks
from tests.fakes import fake_embedding
from tests.played import all_checks


# --- the search, with a fake model -------------------------------------------


def similarity(question: str, chunk: Chunk) -> float:
    return np.dot(fake_embedding(question), fake_embedding(f"{chunk.title}\n\n{chunk.text}"))


@pytest.mark.parametrize("k", [1, 2, 3])
def test_the_closest_chunks_come_first_with_their_similarity(fake_model, kb, k):
    build_index(kb.folder, kb.index)
    expected = [Hit(chunk, similarity("A question", chunk)) for chunk in read_chunks(kb.folder)]
    expected.sort(key=lambda hit: hit.score, reverse=True)
    hits = open_index(kb.folder, kb.index).search("A question", k)
    assert [hit.chunk for hit in hits] == [hit.chunk for hit in expected[:k]]
    assert [hit.score for hit in hits] == pytest.approx([hit.score for hit in expected[:k]], abs=1e-5)


def test_every_sentence_and_every_question_is_searched_too_and_the_best_score_counts(fake_model, kb, monkeypatch):
    """Lines of up to three words are not, unless they ask something. "Thanks a lot" says nothing."""
    build_index(kb.folder, kb.index)
    index = open_index(kb.folder, kb.index)
    searched = []

    def embed(texts):
        searched.extend(texts)
        return [fake_embedding(text) for text in texts]

    monkeypatch.setattr("supportorbit.kb.index.embed", embed)
    message = "Hello,\nHow do I pay you? Which cards?\nI only have PayPal\n\nWhat's new, is it safe, and can I pay cash?\nThanks a lot"
    hits = index.search(message)
    questions = ["How do I pay you?", "Which cards?", "What's new", "is it safe", "can I pay cash?"]
    assert searched == [message, *questions[:2], "I only have PayPal", *questions[2:]]
    for hit in hits:
        assert hit.score == pytest.approx(max(similarity(text, hit.chunk) for text in searched), abs=1e-5)


KINDS = "how what where when why which who can could do does did is are will would should".split()


@pytest.mark.parametrize("word", KINDS)
def test_a_message_is_cut_before_every_kind_of_question(word):
    for joint in (", ", " and ", ", and ", " but ", ", but ", " also "):
        assert pieces_of(f"I paid my bill{joint}{word} x") == ["I paid my bill", f"{word} x"]
    assert pieces_of(f"I PAID MY BILL AND {word.upper()} X") == ["I PAID MY BILL", f"{word.upper()} X"]
    assert pieces_of(f"Hi! {word.capitalize()} x") == [f"{word.capitalize()} x"], "a short question without a question mark"
    assert pieces_of(f"I paid my bill and {word}ever is right") == [f"I paid my bill and {word}ever is right"]


def test_a_question_without_an_article_brings_in_its_own(monkeypatch):
    """One question can take all the places. Then the two clearest of the others add theirs. Nothing is pushed out."""
    scores = {  # how close each piece of the message comes to the chunks 1 to 6
        "How do I pay?": [0.9, 0.8, 0, 0, 0, 0],
        "Why?": [0, 0, 0.3, 0, 0, 0],
        "Is it safe?": [0, 0, 0, 0.6, 0, 0],
        "Is it secure?": [0, 0, 0, 0.55, 0, 0],
        "We had a good summer.": [0, 0, 0, 0, 0.7, 0],
        "can I stop": [0, 0, 0, 0, 0, 0.5],  # not everybody types a question mark
    }
    message = " ".join(scores)
    monkeypatch.setattr("supportorbit.kb.index.embed", lambda texts: [scores.get(text, [0] * 6) for text in texts])
    index = Index([Chunk(id=str(n), article=f"KB-0{n}", title="", text="") for n in range(1, 7)], np.eye(6))
    for k, expected in (
        (1, {"1": 0.9, "4": 0.6, "6": 0.5}),
        (2, {"1": 0.9, "2": 0.8, "4": 0.6, "6": 0.5}),
        (4, {"1": 0.9, "2": 0.8, "5": 0.7, "4": 0.6, "6": 0.5, "3": 0.3}),
        (6, {"1": 0.9, "2": 0.8, "5": 0.7, "4": 0.6, "6": 0.5, "3": 0.3}),
    ):
        assert [(hit.chunk.id, hit.score) for hit in index.search(message, k)] == list(expected.items()), k


def test_without_an_index_it_says_what_to_do(fake_model, kb):
    with pytest.raises(IndexNotReady, match="uv run supportorbit ingest"):
        open_index(kb.folder, kb.index)
    assert not kb.index.exists(), "an empty index would look like a real one"


@pytest.mark.parametrize("damage", ["", "{}"])
def test_a_damaged_manifest_counts_as_no_index(fake_model, kb, damage):
    build_index(kb.folder, kb.index)
    (kb.index / "manifest.json").write_text(damage, encoding="utf-8")
    with pytest.raises(IndexNotReady, match="uv run supportorbit ingest"):
        open_index(kb.folder, kb.index)


def lose_the_database(folder):
    (folder / "chroma.sqlite3").unlink()


def lose_one_chunk(folder):
    client = chromadb.PersistentClient(path=str(folder))
    client.get_collection("articles", embedding_function=None).delete(ids=["KB-02.1"])
    client.close()


@pytest.mark.parametrize("damage", [lose_the_database, lose_one_chunk])
def test_a_damaged_index_is_refused_although_its_manifest_is_fine(fake_model, kb, damage):
    build_index(kb.folder, kb.index)
    damage(kb.index)
    with pytest.raises(IndexNotReady, match="uv run supportorbit ingest"):
        open_index(kb.folder, kb.index)
    build_index(kb.folder, kb.index)
    assert len(open_index(kb.folder, kb.index).chunks) == 3


def test_an_index_that_is_out_of_date_is_refused(fake_model, kb):
    build_index(kb.folder, kb.index)
    kb(1, "Changed.")
    with pytest.raises(IndexNotReady, match="out of date.*uv run supportorbit ingest"):
        open_index(kb.folder, kb.index)
    build_index(kb.folder, kb.index)
    assert "Changed." in [hit.chunk.text for hit in open_index(kb.folder, kb.index).search("A question")]


# --- the real articles and the real search model -----------------------------


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    folder = tmp_path_factory.mktemp("index")
    for _ in range(2):
        build_index(index_folder=folder)
    return open_index(index_folder=folder)


def test_no_article_gets_lost(index):
    """Chroma's own search sometimes lost one, once `ingest` had run a second time."""
    assert {hit.chunk for hit in index.search("Hello", k=100)} == set(read_chunks(FOLDER))


NOT_FOUND = "A payment was put against the wrong invoice"  # known and accepted
FOUND_LATE = {  # the right article is only the fourth or the fifth
    "Will you warn me before my annual subscription is renewed?",
    "I want to remove one of my bank accounts from the app",
    "We moved offices, how do I update what's printed on my invoices?",
    "If I downgrade, what happens to the people in my account?",
    "bank app says Tallybrindle took 29.00 twice on the 3rd?? and theres another one for 14.50 I dont recognise at all. "
    "which one is mine and which is the mistake",
}


def test_the_real_questions_find_their_articles(index):
    results = ask_all(index)
    assert {len(result.hits) for results in results.values() for result in results} == {measure_search.TOP}, "added chunks do not count"
    assert [len(results[name]) for name in ("blind", "details", "none")] == [49, 76, 10]
    answered = results["blind"] + results["details"]
    assert {result.wanted for result in answered} == {article.id for article in load_articles()}
    csv = results["blind"][0]
    assert csv.question == "how do I export data to CSV" and csv.wanted == "KB-01" and csv.is_correct, "the spec asks for this"
    late = {result.question: result.wanted for result in answered if not result.is_correct}
    assert set(late) <= {NOT_FOUND, *FOUND_LATE}
    for question, wanted in late.items():  # the agent gets more than three
        assert wanted in [hit.chunk.article for hit in index.search(question, CHUNKS)] or question == NOT_FOUND


def test_two_questions_that_count_as_the_same_one_find_the_right_article_just_as_well(index):
    """Otherwise, the cache would hand out articles that do not help. Without a question mark, one or two others can change."""

    def found(question: str, wanted: str) -> bool:
        return wanted in [hit.chunk.article for hit in index.search(question, CHUNKS)]

    for result in [result for name, results in ask_all(index).items() for result in results if name != "none"]:
        assert found(same(result.question), result.wanted) == found(result.question, result.wanted), result.question


SMALL_TALK = """Hi there, hope you had a good weekend. We finally got the new sign up at the shop, and the whole
street came to look at it. My sister helped with the cakes, and the kids ran around until nine in the evening.
Business has been slow since the rain started, but that is how it goes in winter. Next month we want to paint the
back room, probably yellow, although my husband says green. """


@pytest.mark.parametrize(
    ("message", "articles"),
    [
        (f"{SMALL_TALK} How do I chase up clients who haven't paid?", {"KB-16"}),
        ("What does the yearly plan cost? And how do I connect my bank?", {"KB-04", "KB-18"}),
        (f"{SMALL_TALK} {SMALL_TALK} Reset my password?", {"KB-21"}),
    ],
    ids=["behind small talk", "two questions", "a short question in a long mail"],
)
def test_a_question_is_found_wherever_it_stands_in_the_message(index, message, articles):
    hits = index.search(message)
    assert articles <= {hit.chunk.article for hit in hits}
    assert len(hits) <= 3 + ADDED, "one search per sentence must not give one result per sentence"


@pytest.mark.parametrize(
    ("message", "articles"),
    [
        ("How much is the receipt scanner, and how do I turn on two-step sign-in?", {"KB-04", "KB-22"}),
        ("How do I add my logo, how do I invite a colleague, and can I get my invoices as CSV?", {"KB-15", "KB-20", "KB-01"}),
    ],
    ids=["two", "three"],
)
def test_several_questions_in_one_sentence_all_find_their_article(index, message, articles):
    assert articles <= {hit.chunk.article for hit in index.search(message, CHUNKS)}


@pytest.mark.parametrize(
    ("message", "article"),
    [
        (
            "I can't get in!! Why? What is wrong with this thing? Is it down? Is it me? Can you see it on your side? "
            "I forgot my password I think",
            "KB-21",
        ),
        (
            "Hello? Is anybody there? Can someone please help me? My bank transactions stopped coming in last week. "
            "What is going on? Is this a known problem? When will it be fixed?",
            "KB-18",
        ),
        (
            "I paid a client back half of her money. Is that a refund? Where does it go? Do I need a new invoice? "
            "Is it an expense? Will my tax change? How do I put that in the books?",
            "KB-17",
        ),
    ],
    ids=["password", "bank", "refund"],
)
def test_small_questions_do_not_push_the_right_article_out(index, message, article):
    """An earlier version kept a place for every question. "Is it me?" got one, and the article with the answer got none."""
    hits = index.search(message, CHUNKS)
    assert article in [hit.chunk.article for hit in hits]
    assert len(hits) <= CHUNKS + ADDED


def test_eval_cases_can_find_the_article_they_ask_for(index):
    """If no message of the customer finds the article, no agent can pass the case.

    A follow-up may not find it alone. E14 only says "could she change things as well?", so once the
    agent has a memory, it has to search with the earlier messages too.
    """
    checked = 0
    for case in load_cases():
        messages = [turn.say for session in case.sessions for turn in session.turns]
        for wanted in [wanted for checks in all_checks(case) if isinstance(checks.cites, list) for wanted in checks.cites]:
            allowed = {wanted} if isinstance(wanted, str) else set(wanted)
            found = {hit.chunk.article for message in messages for hit in index.search(message)}
            assert allowed & found, f"{case.id} wants {wanted}, but the search finds {sorted(found)}"
            checked += 1
    assert checked >= 7


# --- the script --------------------------------------------------------------


def test_the_report_counts_and_judges_honestly():
    def result(question, wanted, *found):
        return Result(question, wanted, [Hit(Chunk(f"{article}.1", article, "A title", "Text"), score) for article, score in found])

    text = report(
        {
            "blind": [
                result("first", "KB-01", ("KB-01", 0.9), ("KB-02", 0.8), ("KB-03", 0.7)),
                result("third", "KB-01", ("KB-02", 0.6), ("KB-03", 0.5), ("KB-01", 0.4)),
                result("missed", "KB-01", ("KB-02", 0.7), ("KB-03", 0.6), ("KB-04", 0.5)),
            ],
            "details": [result("detail", "KB-05", ("KB-05", 0.5), ("KB-06", 0.4), ("KB-07", 0.3))],
            "none": [result("no answer", None, ("KB-08", 0.3), ("KB-09", 0.2), ("KB-10", 0.1))],
        }
    )
    for line in (
        "| Blind | **2 of 3** | 1 of 3 | 0.60 to 0.90 |",
        "| About details | **1 of 1** | 1 of 1 | 0.50 to 0.50 |",
        "| No article answers them | - | - | 0.30 to 0.30 |",
        "| correct | third | KB-01 | KB-02.1 (0.60), KB-03.1 (0.50), KB-01.1 (0.40) |",
        "| **incorrect** | missed | KB-01 | KB-02.1 (0.70), KB-03.1 (0.60), KB-04.1 (0.50) |",
        "| - | no answer | none | KB-08.1 (0.30), KB-09.1 (0.20), KB-10.1 (0.10) |",
    ):
        assert line in text.splitlines()


def test_the_script_shows_what_one_question_finds(index, monkeypatch, capsys):
    monkeypatch.setattr(measure_search, "open_index", lambda: index)
    measure_search.main(["how do I export data to CSV"])
    printed = capsys.readouterr().out
    assert printed.startswith("--- 1. KB-01.1, Export your data to CSV (score 0.8")
    assert "Open **Reports** and choose **Export**." in printed
    assert printed.count("\n--- ") == 2


def test_the_script_explains_a_missing_index(monkeypatch):
    def refuse():
        raise IndexNotReady("Run this first.")

    monkeypatch.setattr(measure_search, "open_index", refuse)
    with pytest.raises(SystemExit, match="Run this first."):
        measure_search.main([])

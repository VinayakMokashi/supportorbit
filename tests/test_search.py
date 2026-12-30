"""Questions in, help articles out."""

import subprocess
import sys
from math import hypot

import pytest

from evals.schema import load_cases
from scripts.measure_search import Result, ask_all, report
from supportorbit.kb.articles import load_articles
from supportorbit.kb.chunks import Chunk
from supportorbit.kb.index import Hit, IndexNotReady, build_index, open_index, read_chunks
from tests.fakes import fake_embedding


def cosine(one: list[float], other: list[float]) -> float:
    return sum(a * b for a, b in zip(one, other, strict=True)) / (hypot(*one) * hypot(*other))


# --- the search, with a fake model -------------------------------------------


@pytest.mark.parametrize("k", [1, 2, 3])
def test_the_closest_chunks_come_first_with_their_similarity(fake_model, kb, k):
    build_index(kb.folder, kb.index)
    question = fake_embedding("A question")
    expected = [Hit(chunk, cosine(question, fake_embedding(f"{chunk.title}\n\n{chunk.text}"))) for chunk in read_chunks(kb.folder)]
    expected.sort(key=lambda hit: hit.score, reverse=True)
    hits = open_index(kb.folder, kb.index).search("A question", k)
    assert [hit.chunk for hit in hits] == [hit.chunk for hit in expected[:k]]
    assert [hit.score for hit in hits] == pytest.approx([hit.score for hit in expected[:k]], abs=1e-5)


def test_without_an_index_it_says_what_to_do(fake_model, kb):
    with pytest.raises(IndexNotReady, match="uv run supportorbit ingest"):
        open_index(kb.folder, kb.index)
    assert not kb.index.exists(), "an empty index would look like a real one"


def test_an_index_that_is_out_of_date_is_refused(fake_model, kb):
    build_index(kb.folder, kb.index)
    kb(1, "Changed.")
    with pytest.raises(IndexNotReady, match="have changed.*uv run supportorbit ingest"):
        open_index(kb.folder, kb.index)
    build_index(kb.folder, kb.index)
    assert "Changed." in [hit.chunk.text for hit in open_index(kb.folder, kb.index).search("A question")]


def test_a_chunk_that_another_program_deleted_is_left_out(fake_model, kb):
    build_index(kb.folder, kb.index)
    index = open_index(kb.folder, kb.index)
    assert len(index.search("A question")) == 3
    delete = (
        "import chromadb, sys; client = chromadb.PersistentClient(sys.argv[1]); "
        "client.get_collection('articles', embedding_function=None).delete(ids=['KB-02.1'])"
    )
    subprocess.run([sys.executable, "-c", delete, str(kb.index)], check=True)
    assert {hit.chunk.id for hit in index.search("A question")} == {"KB-01.1", "KB-02.2"}


# --- the real articles and the real search model -----------------------------


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    folder = tmp_path_factory.mktemp("index")
    build_index(index_folder=folder)
    index = open_index(index_folder=folder)
    yield index
    index.close()


def test_the_real_questions_find_their_articles(index):
    results = ask_all(index)
    assert {result.wanted for result in results} == {article.id for article in load_articles()} | {"none"}
    [csv] = [result for result in results if result.question == "how do I export data to CSV"]
    assert csv.wanted == "KB-01" and csv.is_correct, "the requirements name this question"
    misses = [result.question for result in results if result.wanted != "none" and not result.is_correct]
    assert len(misses) <= 1, misses


def test_eval_cases_can_find_the_article_they_ask_for(index):
    """If the search cannot find it, no agent can pass the case."""
    checked = 0
    for case in load_cases():
        messages = [turn.say for session in case.sessions for turn in session.turns]
        for wanted in case.checks.cites if isinstance(case.checks.cites, list) else []:
            allowed = {wanted} if isinstance(wanted, str) else set(wanted)
            found = {hit.chunk.article for message in messages for hit in index.search(message)}
            assert allowed & found, f"{case.id} wants {wanted}, but the search finds {sorted(found)}"
            checked += 1
    assert checked >= 7


# --- the report --------------------------------------------------------------


def test_the_report_counts_and_judges_honestly():
    def hits(*articles):
        return [Hit(Chunk(f"{article}.1", article, "A title", "Text"), 0.9 - place / 10) for place, article in enumerate(articles)]

    text = report(
        [
            Result("first", "KB-01", hits("KB-01", "KB-02", "KB-03")),
            Result("third", "KB-01", hits("KB-02", "KB-03", "KB-01")),
            Result("missed", "KB-01", hits("KB-02", "KB-03", "KB-04")),
            Result("no answer", "none", hits("KB-05", "KB-06", "KB-07")),
        ]
    )
    assert "among the first three: **2 of 3 (67%)**" in text
    assert "in first place: 1 of 3 (33%)" in text
    assert "| correct | third | KB-01 | KB-02.1 (0.90), KB-03.1 (0.80), KB-01.1 (0.70) |" in text
    assert "| **incorrect** | missed | KB-01 | KB-02.1 (0.90), KB-03.1 (0.80), KB-04.1 (0.70) |" in text
    assert "| no answer | KB-05.1 (0.90), KB-06.1 (0.80), KB-07.1 (0.70) |" in text

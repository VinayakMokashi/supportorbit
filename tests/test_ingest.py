"""From help articles to a search index."""

import hashlib
import json

import chromadb
import pytest

from supportorbit.cli import main
from supportorbit.kb.articles import Article, load_articles
from supportorbit.kb.chunks import MAX_WORDS, split
from supportorbit.kb.embeddings import _model, embed, fits
from supportorbit.kb.index import Index, Manifest, build_index


def words(number: int) -> str:
    return " ".join(["word"] * number)


# --- cutting -----------------------------------------------------------------

# Every part has ten words, because "##" and the heading count as two.
FOUR_PARTS = f"{words(10)}\n\n## One\n\n{words(8)}\n\n## Two\n\n{words(8)}\n\n## Three\n\n{words(8)}"


@pytest.mark.parametrize(
    ("max_words", "sections"),
    [(40, [""]), (39, ["", "Three"]), (20, ["", "Two"]), (19, ["", "One", "Two", "Three"])],
)
def test_sections_share_a_chunk_until_it_is_full(max_words, sections):
    chunks = split(Article("KB-90", "A title", "Data", FOUR_PARTS), max_words)
    assert [chunk.section for chunk in chunks] == sections
    assert [chunk.id for chunk in chunks] == [f"KB-90.{number}" for number in range(1, len(sections) + 1)]
    assert {(chunk.article, chunk.title, chunk.category) for chunk in chunks} == {("KB-90", "A title", "Data")}
    assert "\n\n".join(chunk.text for chunk in chunks) == FOUR_PARTS


def test_only_main_headings_are_places_to_cut():
    text = "## One\n\na b c\n\n### Detail\n\nd e f\n\nPress ## twice."
    assert [chunk.text for chunk in split(Article("KB-90", "A title", "Data", text), 13)] == [text]
    with pytest.raises(ValueError, match="13 words"):
        split(Article("KB-90", "A title", "Data", text), 12)


def test_a_part_that_is_too_long_is_refused():
    """Cutting it anywhere could separate a step from the one before it. The author should add a heading."""
    with pytest.raises(ValueError, match="KB-90.*## One.*22 words"):
        split(Article("KB-90", "A title", "Data", f"{words(5)}\n\n## One\n\n{words(20)}"), 21)


def test_nothing_gets_lost_when_the_real_articles_are_cut():
    for article in load_articles():
        chunks = split(article)
        assert "\n\n".join(chunk.text for chunk in chunks) == article.text
        assert all(len(chunk.text.split()) <= MAX_WORDS for chunk in chunks)


# --- embeddings, made by the real model --------------------------------------


def test_similar_texts_get_similar_embeddings():
    export, download, password = embed(["Export data as CSV", "Download my invoices as a spreadsheet", "Reset a password"])

    def similarity(one, other):
        return sum(a * b for a, b in zip(one, other, strict=True))

    assert len(export) == 384
    assert similarity(export, export) == pytest.approx(1)
    assert similarity(export, download) > similarity(export, password) + 0.1


def test_we_notice_when_the_model_would_not_read_to_the_end():
    assert fits(words(500))
    assert not fits(words(520))


def test_no_internet_is_needed_once_the_model_is_here(monkeypatch):
    embed(["This downloads the model, if it is not here yet."])
    attempts = []

    def refuse(_, address):
        attempts.append(address)
        raise OSError("no internet in this test")

    monkeypatch.setattr("socket.socket.connect", refuse)
    _model.cache_clear()
    assert len(embed(["Hello"])[0]) == 384
    assert attempts == [], "it should not even try"


# --- storing -----------------------------------------------------------------


def fake_embedding(text: str) -> list[float]:
    """Numbers that depend on the text and mean nothing. Enough to test the storing, and fast."""
    return [byte / 255 for byte in hashlib.sha256(text.encode()).digest()]


@pytest.fixture
def fake_model(monkeypatch):
    monkeypatch.setattr("supportorbit.kb.index.embed", lambda texts: [fake_embedding(text) for text in texts])
    monkeypatch.setattr("supportorbit.kb.index.fits", lambda text: "far too long" not in text)


@pytest.fixture
def kb(tmp_path):
    """Two small articles, one of which has to be cut in two. Call it to write another one."""

    def write(number: int, text: str) -> None:
        header = f"---\nid: KB-{number:02d}\ntitle: Article {number}\ncategory: Data\n---\n\n"
        (tmp_path / "kb" / f"kb-{number:02d}-test.md").write_text(header + text, encoding="utf-8")

    (tmp_path / "kb").mkdir()
    write(1, "Short.")
    write(2, f"Long.\n\n## First\n\n{words(200)}\n\n## Second\n\n{words(200)}")
    write.folder, write.index = tmp_path / "kb", tmp_path / "index"
    return write


def stored(folder) -> dict[str, tuple[str, dict]]:
    """What a stranger finds in the index: id -> text and labels."""
    client = chromadb.PersistentClient(path=str(folder))
    found = client.get_collection("articles", embedding_function=None).get()
    client.close()
    return {id: (text, labels) for id, text, labels in zip(found["ids"], found["documents"], found["metadatas"], strict=True)}


def test_a_small_collection_gives_the_expected_chunks(fake_model, kb):
    manifest = build_index(kb.folder, kb.index)
    assert (manifest.articles, manifest.chunks, manifest.embeddings) == (2, 3, 3)
    found = stored(kb.index)
    assert list(found) == ["KB-01.1", "KB-02.1", "KB-02.2"]
    assert found["KB-01.1"] == ("Short.", {"article": "KB-01", "title": "Article 1", "category": "Data", "section": ""})
    assert found["KB-02.2"][0].startswith("## Second") and found["KB-02.2"][1]["section"] == "Second"
    assert json.loads((kb.index / "manifest.json").read_text(encoding="utf-8")) == vars(manifest)


def test_the_title_is_part_of_what_is_searched(fake_model, kb):
    """The second half of a long article may never mention what the article is about."""
    build_index(kb.folder, kb.index)
    client = chromadb.PersistentClient(path=str(kb.index))
    found = client.get_collection("articles", embedding_function=None).get(ids=["KB-02.2"], include=["embeddings"])
    client.close()
    assert found["embeddings"][0] == pytest.approx(fake_embedding(f"Article 2\n\n## Second\n\n{words(200)}"))


def test_a_wrong_number_of_chunks_is_an_error(fake_model, kb, monkeypatch):
    monkeypatch.setattr(Index, "count", lambda self: 2)
    with pytest.raises(RuntimeError, match="made 3 chunks, but the index holds 2"):
        build_index(kb.folder, kb.index)
    assert not (kb.index / "manifest.json").exists()


def test_running_it_again_changes_nothing(fake_model, kb):
    first = build_index(kb.folder, kb.index)
    before = stored(kb.index)
    second = build_index(kb.folder, kb.index)
    assert stored(kb.index) == before
    assert second.kb_version == first.kb_version


def test_the_new_index_replaces_the_old_one(fake_model, kb):
    first = build_index(kb.folder, kb.index)
    open_elsewhere = Index(kb.index)
    kb(1, "Changed.")
    (kb.folder / "kb-02-test.md").unlink()
    second = build_index(kb.folder, kb.index)
    assert {id: text for id, (text, _) in stored(kb.index).items()} == {"KB-01.1": "Changed."}
    assert second.kb_version != first.kb_version
    assert open_elsewhere.count() == 1, "a program that has the index open must keep working"
    open_elsewhere.close()


@pytest.mark.parametrize("bad", ["This is far too long.", ""])
def test_a_failed_run_keeps_the_old_index(fake_model, kb, bad):
    build_index(kb.folder, kb.index)
    before = stored(kb.index), (kb.index / "manifest.json").read_bytes()
    kb(3, bad)
    with pytest.raises(ValueError, match="KB-03|kb-03"):
        build_index(kb.folder, kb.index)
    assert (stored(kb.index), (kb.index / "manifest.json").read_bytes()) == before


@pytest.mark.parametrize("change", ["title: Article 1", "category: Data", "Short."])
def test_every_change_gives_a_new_version(fake_model, kb, change):
    path = kb.folder / "kb-01-test.md"
    first = build_index(kb.folder, kb.index)
    path.write_text(path.read_text(encoding="utf-8").replace(change, f"{change}!"), encoding="utf-8")
    assert build_index(kb.folder, kb.index).kb_version != first.kb_version


def test_the_real_articles_are_all_stored(tmp_path):
    """25 articles, and only the longest one is cut in two. The second run must not add anything."""
    expected = [chunk.id for article in load_articles() for chunk in split(article)]
    assert len(expected) == 26 and [id for id in expected if not id.endswith(".1")] == ["KB-18.2"]
    for _ in range(2):
        manifest = build_index(index_folder=tmp_path)
        assert (manifest.articles, manifest.chunks, manifest.embeddings) == (25, 26, 26)
        assert sorted(stored(tmp_path)) == expected


# --- the command -------------------------------------------------------------


def test_the_command_reports_the_counts(monkeypatch, capsys):
    made = Manifest("abc123", articles=2, chunks=3, embeddings=3, embedding_model="a-model", built="today")
    monkeypatch.setattr("supportorbit.kb.index.build_index", lambda: made)
    assert main(["ingest"]) == 0
    printed = capsys.readouterr().out
    for line in ("Articles read      2", "Chunks made        3", "Embeddings stored  3, made with a-model", "abc123"):
        assert line in printed

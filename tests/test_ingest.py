"""From help articles to a search index."""

import hashlib
import json
import shutil
from itertools import islice

import chromadb
import huggingface_hub
import pytest

from supportorbit.cli import main
from supportorbit.kb.articles import Article, load_articles
from supportorbit.kb.chunks import MAX_WORDS, Chunk, split
from supportorbit.kb.embeddings import _model, embed, fits
from supportorbit.kb.index import Index, Manifest, build_index


def words(number: int) -> str:
    return " ".join(["word"] * number)


# --- cutting -----------------------------------------------------------------

# Each has ten words, because "##" and the heading count as two.
SECTIONS = [words(10), f"## One\n\n{words(8)}", f"## Two\n\n{words(8)}", f"## Three\n\n{words(8)}"]


@pytest.mark.parametrize(("max_words", "sizes"), [(40, [4]), (39, [3, 1]), (20, [2, 2]), (19, [1, 1, 1, 1])])
def test_sections_share_a_chunk_until_it_is_full(max_words, sizes):
    sections = iter(SECTIONS)
    texts = ["\n\n".join(islice(sections, size)) for size in sizes]
    assert split(Article("KB-90", "A title", "Data", "\n\n".join(SECTIONS)), max_words) == [
        Chunk(f"KB-90.{number}", "KB-90", "A title", text) for number, text in enumerate(texts, 1)
    ]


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

    huggingface_hub.close_session()  # or a connection that is still open could be used without a new attempt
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


def stored(folder) -> dict[str, tuple[str, dict, list[float]]]:
    """What a stranger finds in the index: id -> text, labels and embedding."""
    client = chromadb.PersistentClient(path=str(folder))
    articles = client.get_collection("articles", embedding_function=None)
    found = articles.get(include=["documents", "metadatas", "embeddings"])
    client.close()
    columns = found["documents"], found["metadatas"], found["embeddings"].tolist()
    return dict(zip(found["ids"], zip(*columns, strict=True), strict=True))


def test_a_small_collection_gives_the_expected_chunks(fake_model, kb):
    manifest = build_index(kb.folder, kb.index)
    assert (manifest.articles, manifest.chunks, manifest.embeddings) == (2, 3, 3)
    found = stored(kb.index)
    assert list(found) == ["KB-01.1", "KB-02.1", "KB-02.2"]
    text, labels, embedding = found["KB-02.2"]
    assert text == f"## Second\n\n{words(200)}"
    assert labels == {"article": "KB-02", "title": "Article 2"}
    assert embedding == pytest.approx(fake_embedding(f"Article 2\n\n{text}")), "the title has to be in there"
    assert json.loads((kb.index / "manifest.json").read_text(encoding="utf-8")) == vars(manifest)


def test_a_run_that_stops_halfway_leaves_no_manifest(fake_model, kb, monkeypatch):
    build_index(kb.folder, kb.index)

    def stop(*_):
        raise KeyboardInterrupt

    monkeypatch.setattr(Index, "replace", stop)
    with pytest.raises(KeyboardInterrupt):
        build_index(kb.folder, kb.index)
    assert not (kb.index / "manifest.json").exists()


def test_a_wrong_number_of_chunks_is_an_error(fake_model, kb, monkeypatch):
    monkeypatch.setattr(Index, "count", lambda self: 2)
    with pytest.raises(RuntimeError, match="made 3 chunks, but the index holds 2"):
        build_index(kb.folder, kb.index)
    assert not (kb.index / "manifest.json").exists()


def test_running_it_again_changes_nothing(fake_model, kb):
    first = build_index(kb.folder, kb.index)
    before = stored(kb.index)
    assert build_index(kb.folder, kb.index) == first
    assert stored(kb.index) == before


def test_you_can_delete_the_folder_and_start_over(fake_model, kb):
    """Windows would refuse if one of the files was still open."""
    first = build_index(kb.folder, kb.index)
    shutil.rmtree(kb.index)
    assert build_index(kb.folder, kb.index) == first
    assert len(stored(kb.index)) == 3


def test_the_new_index_replaces_the_old_one(fake_model, kb):
    first = build_index(kb.folder, kb.index)
    open_elsewhere = Index(kb.index)
    kb(1, "Changed.")
    (kb.folder / "kb-02-test.md").unlink()
    second = build_index(kb.folder, kb.index)
    assert open_elsewhere.count() == 1, "an app that has the index open must not get an error"
    open_elsewhere.close()
    found = stored(kb.index)
    assert {id: text for id, (text, _, _) in found.items()} == {"KB-01.1": "Changed."}
    assert found["KB-01.1"][2] == pytest.approx(fake_embedding("Article 1\n\nChanged."))
    assert second.kb_version != first.kb_version


@pytest.mark.parametrize("bad", ["This is far too long.", ""])
def test_a_mistake_in_an_article_leaves_the_old_index_as_it_was(fake_model, kb, bad):
    build_index(kb.folder, kb.index)
    before = stored(kb.index), (kb.index / "manifest.json").read_bytes()
    kb(3, bad)
    with pytest.raises(ValueError, match="KB-03|kb-03"):
        build_index(kb.folder, kb.index)
    assert (stored(kb.index), (kb.index / "manifest.json").read_bytes()) == before


@pytest.mark.parametrize("change", ["title: Article 1", "Short."])
def test_every_change_gives_a_new_version(fake_model, kb, change):
    path = kb.folder / "kb-01-test.md"
    first = build_index(kb.folder, kb.index)
    path.write_text(path.read_text(encoding="utf-8").replace(change, f"{change}!"), encoding="utf-8")
    assert build_index(kb.folder, kb.index).kb_version != first.kb_version


def test_another_model_gives_a_new_version(fake_model, kb, monkeypatch):
    first = build_index(kb.folder, kb.index)
    monkeypatch.setattr("supportorbit.kb.index.EMBEDDING_MODEL", "another-model")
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
    made = Manifest("abc123", articles=2, chunks=3, embeddings=4, embedding_model="a-model")
    monkeypatch.setattr("supportorbit.kb.index.build_index", lambda: made)
    assert main(["ingest"]) == 0
    printed = capsys.readouterr().out
    for line in ("Articles read      2", "Chunks made        3", "Embeddings stored  4, made with a-model", "abc123"):
        assert line in printed

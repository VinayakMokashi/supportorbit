"""The search index: every chunk with its embedding, kept by Chroma in a folder on this computer."""

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import chromadb

from supportorbit.config import EMBEDDING_MODEL, INDEX_DIR
from supportorbit.kb.articles import FOLDER, load_articles
from supportorbit.kb.chunks import Chunk, split
from supportorbit.kb.embeddings import embed, fits


@dataclass(frozen=True)
class Manifest:
    """A note beside the index that says what is in it. Without it, the index is not finished."""

    kb_version: str
    articles: int
    chunks: int
    embeddings: int
    embedding_model: str


@dataclass(frozen=True)
class Hit:
    """A chunk that a search has found."""

    chunk: Chunk
    score: float  # cosine similarity: the higher, the closer to the question; 1 is the most


class IndexNotReady(Exception):
    """Searching now would give old answers, or none at all."""


def read_chunks(folder: Path) -> list[Chunk]:
    return [chunk for article in load_articles(folder) for chunk in split(article)]


def version_of(chunks: list[Chunk]) -> str:
    """Changes with every word in an article, with the way it is cut, and with the model."""
    content = json.dumps([EMBEDDING_MODEL, *(asdict(chunk) for chunk in chunks)])
    return hashlib.sha256(content.encode()).hexdigest()[:10]


def embed_chunks(chunks: list[Chunk]) -> list[list[float]]:
    """The title goes in front: the second half of an article may never say what it is about."""
    texts = [f"{chunk.title}\n\n{chunk.text}" for chunk in chunks]
    too_long = [chunk.id for chunk, text in zip(chunks, texts, strict=True) if not fits(text)]
    if too_long:
        raise ValueError(f"{too_long}: too long for the search model, which would ignore the end")
    return embed(texts)


class Index:
    """Open it once and keep it open. Windows cannot delete the folder before `close()`.

    Chroma keeps the embeddings in memory, so an open index does not notice when another
    program runs `ingest`: it goes on searching the old ones. Restart the app after `ingest`.
    """

    def __init__(self, folder: Path = INDEX_DIR):
        self._client = chromadb.PersistentClient(path=str(folder))
        self._chunks = self._client.get_or_create_collection(
            EMBEDDING_MODEL.replace("/", "-"),  # one per model, because their embeddings do not fit together
            configuration={"hnsw": {"space": "cosine"}},
            embedding_function=None,  # we make the embeddings, so Chroma does not fetch a model of its own
        )

    def replace(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        """Make the index hold these chunks and no others.

        It is updated in place. With a new collection each time, a running app would get an
        error on its next search, and the files of the old collection would stay behind.
        """
        self._chunks.upsert(
            ids=[chunk.id for chunk in chunks],
            embeddings=embeddings,
            documents=[chunk.text for chunk in chunks],
            metadatas=[{"article": chunk.article, "title": chunk.title} for chunk in chunks],
        )
        gone = set(self._chunks.get(include=[])["ids"]) - {chunk.id for chunk in chunks}
        if gone:
            self._chunks.delete(ids=sorted(gone))

    def search(self, question: str, k: int = 3) -> list[Hit]:
        """The chunks that come closest to the question, best first.

        People ask two things at once, or hide the question behind small talk. So we also search
        for every sentence on its own, and a chunk keeps its best score. There is always a
        closest chunk, even if no article has the answer.
        """
        sentences = re.split(r"(?<=[.!?])\s+|\n+", question)
        # Two calls, because within one call every text takes as long as the longest.
        found = self._chunks.query(query_embeddings=embed([question]) + embed(sentences), n_results=k)
        best: dict[str, Hit] = {}
        for one_search in zip(found["ids"], found["documents"], found["metadatas"], found["distances"], strict=True):
            for id, text, labels, distance in zip(*one_search, strict=True):
                if text is None:  # another program has deleted this chunk since we opened the index
                    continue
                hit = Hit(Chunk(id=id, article=labels["article"], title=labels["title"], text=text), score=1 - distance)
                if id not in best or hit.score > best[id].score:
                    best[id] = hit
        return sorted(best.values(), key=lambda hit: hit.score, reverse=True)[:k]

    def count(self) -> int:
        return self._chunks.count()

    def close(self) -> None:
        self._client.close()


def build_index(articles_folder: Path = FOLDER, index_folder: Path = INDEX_DIR) -> Manifest:
    """Read, cut, embed and store all articles. Safe to run again: the result is the same."""
    chunks = read_chunks(articles_folder)
    embeddings = embed_chunks(chunks)

    # Up to here nothing was touched, so a mistake in an article leaves the old index as it was.
    manifest_file = index_folder / "manifest.json"
    manifest_file.unlink(missing_ok=True)
    index = Index(index_folder)
    try:
        index.replace(chunks, embeddings)
        stored = index.count()
    finally:
        index.close()
    if stored != len(chunks):
        raise RuntimeError(f"made {len(chunks)} chunks, but the index holds {stored}")
    manifest = Manifest(
        kb_version=version_of(chunks),
        articles=len({chunk.article for chunk in chunks}),
        chunks=len(chunks),
        embeddings=stored,
        embedding_model=EMBEDDING_MODEL,
    )
    manifest_file.write_text(json.dumps(asdict(manifest), indent=2) + "\n", encoding="utf-8")
    return manifest


def open_index(articles_folder: Path = FOLDER, index_folder: Path = INDEX_DIR) -> Index:
    """The index, ready for searching. Refuses one that is missing, not finished or out of date."""
    try:
        version = json.loads((index_folder / "manifest.json").read_text(encoding="utf-8"))["kb_version"]
    except (FileNotFoundError, ValueError, KeyError):
        raise IndexNotReady("The help articles are not ready for searching. Run: uv run supportorbit ingest") from None
    if version != version_of(read_chunks(articles_folder)):
        raise IndexNotReady("The search index is out of date. Run: uv run supportorbit ingest")
    return Index(index_folder)

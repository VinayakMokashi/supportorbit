"""The search index: every chunk with its embedding.

`ingest` writes it into a folder, with Chroma. The app reads it into memory once and searches there.
"""

import hashlib
import json
import re
import shutil
from dataclasses import asdict, dataclass
from functools import cached_property
from pathlib import Path

import chromadb
import numpy as np
from chromadb.errors import ChromaError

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


# Where a message is cut into pieces: after a sentence, at a new line, and before a second question
# in the same sentence, as in "What does it cost, and how do I pay?"
ASKS = r"(?:how|what|where|when|why|which|who|can|could|do|does|did|is|are|will|would|should)\b"
CUTS = re.compile(rf"(?<=[.!?])\s+|\n+|(?:,|,?\s+(?:and|but|also))\s+(?={ASKS})", re.IGNORECASE)
ADDED = 2  # how many questions can bring in a chunk on top of the best ones


def is_question(text: str) -> bool:
    return text.endswith("?") or bool(re.match(ASKS, text, re.IGNORECASE))


def pieces_of(message: str) -> list[str]:
    """Its sentences and its questions, for searching each of them on its own."""
    # Short lines such as "Thanks a lot" say nothing. Short questions do: "Where's my order?"
    return [part for part in CUTS.split(message) if len(part.split()) > 3 or is_question(part)]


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


def build_index(articles_folder: Path = FOLDER, index_folder: Path = INDEX_DIR) -> Manifest:
    """Read, cut, embed and store all articles. Everything that was in the index folder is deleted."""
    chunks = read_chunks(articles_folder)
    embeddings = embed_chunks(chunks)

    # Up to here nothing was touched, so a mistake in an article leaves the old index as it was.
    manifest_file = index_folder / "manifest.json"
    manifest_file.unlink(missing_ok=True)
    if index_folder.exists():
        shutil.rmtree(index_folder)
    client = chromadb.PersistentClient(path=str(index_folder))
    try:
        # We make the embeddings, so Chroma must not fetch a model of its own.
        collection = client.create_collection("articles", embedding_function=None)
        collection.add(
            ids=[chunk.id for chunk in chunks],
            embeddings=embeddings,
            documents=[chunk.text for chunk in chunks],
            metadatas=[{"article": chunk.article, "title": chunk.title} for chunk in chunks],
        )
        stored = collection.count()
    finally:
        client.close()  # Windows cannot delete a folder while one of its files is open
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


@dataclass(frozen=True)
class Index:
    """All chunks and their embeddings, in memory. A running app keeps them until it is restarted."""

    chunks: list[Chunk]
    embeddings: np.ndarray  # one row for each chunk

    @cached_property
    def version(self) -> str:
        """Of the articles that we search right now. The files can be newer, because a running app does not read them again."""
        return version_of(self.chunks)

    def search(self, question: str, k: int = 3) -> list[Hit]:
        """The `k` chunks that come closest to the question, and up to two more. The best comes first.

        People ask two things at once, or hide the question behind small talk. So we also search
        for every sentence and every question on its own, and a chunk keeps its best score. One
        question can still take all `k` places. So if the closest chunk of another question is
        missing, we add it. We do that for two questions at most, and those that fit an article
        best go first: "Why?" fits none. Nothing is ever pushed out for them. Something always
        comes back, even if no article has the answer.

        We compare with every chunk. Chroma has a search of its own, which is faster with
        millions of chunks, but it is approximate, and in our tests it sometimes lost one.
        """
        pieces = pieces_of(question)
        # Two calls, because within one call every text takes as long as the longest.
        asked = np.array(embed([question]) + embed(pieces))
        # Embeddings have length 1. For such vectors, this product is the cosine similarity.
        scores = asked @ self.embeddings.T  # a row for each text, a column for each chunk
        best = scores.max(axis=0)
        order = list(np.argsort(-best))
        questions = [row for row, piece in zip(scores[1:], pieces, strict=True) if is_question(piece)]
        closest = dict.fromkeys(row.argmax() for row in sorted(questions, key=max, reverse=True))
        added = [i for i in closest if i not in order[:k]][:ADDED]
        return [Hit(self.chunks[i], float(best[i])) for i in sorted([*order[:k], *added], key=lambda i: -best[i])]


def open_index(articles_folder: Path = FOLDER, index_folder: Path = INDEX_DIR) -> Index:
    """Read the index into memory. Refuses one that is missing, not finished, damaged or out of date."""
    expected = read_chunks(articles_folder)
    try:
        version = json.loads((index_folder / "manifest.json").read_text(encoding="utf-8"))["kb_version"]
        index = read_index(index_folder)
    except (FileNotFoundError, ValueError, KeyError, ChromaError):
        index = None
    if index is None or version != version_of(expected) or index.chunks != expected:
        raise IndexNotReady("The search index is missing or out of date. Run: uv run supportorbit ingest")
    return index


def read_index(index_folder: Path) -> Index:
    client = chromadb.PersistentClient(path=str(index_folder))
    try:
        collection = client.get_collection("articles", embedding_function=None)
        found = collection.get(include=["documents", "metadatas", "embeddings"])
    finally:
        client.close()
    rows = zip(found["ids"], found["documents"], found["metadatas"], strict=True)
    chunks = [Chunk(id=id, article=labels["article"], title=labels["title"], text=text) for id, text, labels in rows]
    return Index(chunks, found["embeddings"])

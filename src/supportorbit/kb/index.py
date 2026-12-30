"""The search index: every chunk with its embedding, kept by Chroma in a folder on this computer."""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import chromadb

from supportorbit.config import EMBEDDING_MODEL, INDEX_DIR
from supportorbit.kb.articles import FOLDER, load_articles
from supportorbit.kb.chunks import Chunk, split
from supportorbit.kb.embeddings import embed, fits


@dataclass(frozen=True)
class Manifest:
    """A note beside the index that says what is in it."""

    kb_version: str
    articles: int
    chunks: int
    embeddings: int
    embedding_model: str
    built: str


def version_of(chunks: list[Chunk]) -> str:
    """Changes with every word in an article, with the way it is cut, and with the model."""
    content = json.dumps([EMBEDDING_MODEL, *(asdict(chunk) for chunk in chunks)])
    return hashlib.sha256(content.encode()).hexdigest()[:10]


class Index:
    """Open it once and keep it open. Windows cannot delete the folder before `close()`."""

    def __init__(self, folder: Path = INDEX_DIR):
        self._client = chromadb.PersistentClient(path=str(folder))
        self._chunks = self._client.get_or_create_collection(
            "articles",
            configuration={"hnsw": {"space": "cosine"}},
            embedding_function=None,  # we make the embeddings, so Chroma does not fetch a model of its own
        )

    def replace(self, chunks: list[Chunk]) -> None:
        """Make the index hold these chunks and nothing else.

        It is updated in place. Emptying it first would break a program that has it open, and
        a crash halfway would leave us without an index.
        """
        texts = [f"{chunk.title}\n\n{chunk.text}" for chunk in chunks]
        too_long = [chunk.id for chunk, text in zip(chunks, texts, strict=True) if not fits(text)]
        if too_long:
            raise ValueError(f"{too_long}: too long for the search model, which would ignore the end")
        self._chunks.upsert(
            ids=[chunk.id for chunk in chunks],
            embeddings=embed(texts),
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {"article": chunk.article, "title": chunk.title, "category": chunk.category, "section": chunk.section}
                for chunk in chunks
            ],
        )
        gone = set(self._chunks.get(include=[])["ids"]) - {chunk.id for chunk in chunks}
        if gone:
            self._chunks.delete(ids=sorted(gone))

    def count(self) -> int:
        return self._chunks.count()

    def close(self) -> None:
        self._client.close()


def build_index(articles_folder: Path = FOLDER, index_folder: Path = INDEX_DIR) -> Manifest:
    """Read, cut, embed and store all articles. Safe to run again: the result is the same."""
    articles = load_articles(articles_folder)
    chunks = [chunk for article in articles for chunk in split(article)]
    index = Index(index_folder)
    try:
        index.replace(chunks)
        stored = index.count()
    finally:
        index.close()
    if stored != len(chunks):
        raise RuntimeError(f"made {len(chunks)} chunks, but the index holds {stored}")
    manifest = Manifest(
        kb_version=version_of(chunks),
        articles=len(articles),
        chunks=len(chunks),
        embeddings=stored,
        embedding_model=EMBEDDING_MODEL,
        built=datetime.now(UTC).isoformat(timespec="seconds"),
    )
    (index_folder / "manifest.json").write_text(json.dumps(asdict(manifest), indent=2) + "\n", encoding="utf-8")
    return manifest

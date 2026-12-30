"""The search index: every chunk with its embedding, kept by Chroma in a folder on this computer."""

import hashlib
import json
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
            "articles",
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

    def count(self) -> int:
        return self._chunks.count()

    def close(self) -> None:
        self._client.close()


def build_index(articles_folder: Path = FOLDER, index_folder: Path = INDEX_DIR) -> Manifest:
    """Read, cut, embed and store all articles. Safe to run again: the result is the same."""
    articles = load_articles(articles_folder)
    chunks = [chunk for article in articles for chunk in split(article)]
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
        articles=len(articles),
        chunks=len(chunks),
        embeddings=stored,
        embedding_model=EMBEDDING_MODEL,
    )
    manifest_file.write_text(json.dumps(asdict(manifest), indent=2) + "\n", encoding="utf-8")
    return manifest

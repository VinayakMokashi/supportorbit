"""Turns texts into embeddings: 384 numbers each, close together when two texts mean similar things.

The model runs on this computer. It costs nothing, and no text is sent anywhere.
"""

import os
import sys
from functools import cache

from supportorbit.config import EMBEDDING_MODEL, MODEL_DIR

MAX_TOKENS = 512  # the model ignores everything after that, without a warning


@cache
def _model():
    """Takes seconds to load, so this happens once, and only when somebody needs it."""
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")  # a long but harmless message on Windows
    from fastembed import TextEmbedding
    from loguru import logger

    logger.disable("fastembed")  # it reports an error when the model is not here yet, which is normal once
    try:
        return TextEmbedding(EMBEDDING_MODEL, cache_dir=str(MODEL_DIR), local_files_only=True)
    except ValueError:
        print("Downloading the search model (about 70 MB). This happens only once.", file=sys.stderr)
        return TextEmbedding(EMBEDDING_MODEL, cache_dir=str(MODEL_DIR))


def embed(texts: list[str]) -> list[list[float]]:
    return [vector.tolist() for vector in _model().embed(texts)]


def fits(text: str) -> bool:
    """Will the model read this text to its end?"""
    return _model().token_count(text) < MAX_TOKENS

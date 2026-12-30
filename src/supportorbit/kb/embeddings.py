"""Turns texts into embeddings: 384 numbers each, close together when two texts mean similar things.

The model runs on this computer. It costs nothing, and no text is sent anywhere.
"""

import os
from functools import cache

from supportorbit.config import EMBEDDING_MODEL, MODEL_DIR

MAX_TOKENS = 512  # the model ignores everything after that, without a warning


@cache
def _model():
    """Takes seconds to load, so this happens once, and only when somebody needs it.

    The first time ever, the model is downloaded. After that, the library finds it in
    MODEL_DIR and does not go online.
    """
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")  # a long but harmless message on Windows
    from fastembed import TextEmbedding

    return TextEmbedding(EMBEDDING_MODEL, cache_dir=str(MODEL_DIR))


def embed(texts: list[str]) -> list[list[float]]:
    return [vector.tolist() for vector in _model().embed(texts)]


def fits(text: str) -> bool:
    """Will the model read this text to its end?"""
    return _model().token_count(text) < MAX_TOKENS

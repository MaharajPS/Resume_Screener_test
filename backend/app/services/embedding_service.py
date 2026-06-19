import asyncio
import hashlib
import re
from functools import lru_cache
from typing import List

import numpy as np

from app.core.config import get_settings


@lru_cache(maxsize=1)
def _load_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(get_settings().embedding_model_name)


def _fallback_encode(texts: tuple[str, ...], dimensions: int = 384) -> np.ndarray:
    vectors = np.zeros((len(texts), dimensions), dtype="float32")
    for row, text in enumerate(texts):
        tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9+#./-]*", text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vectors[row, index] += sign
        norm = np.linalg.norm(vectors[row])
        if norm:
            vectors[row] = vectors[row] / norm
    return vectors


def _encode_sync(texts: tuple[str, ...]) -> np.ndarray:
    try:
        model = _load_model()
        vectors = model.encode(
            list(texts),
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype="float32")
    except Exception:
        return _fallback_encode(texts)


async def encode_texts(texts: List[str]) -> np.ndarray:
    return await asyncio.to_thread(_encode_sync, tuple(texts))

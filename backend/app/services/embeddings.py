"""Local, in-process embeddings via fastembed (ONNX runtime, CPU, no API key).

Chosen over an API-based embedding provider (OpenAI/Cohere) because OpenRouter
itself is a chat-completions proxy with no clean embeddings endpoint across
its free tier, and pulling in a second API key/provider just for embeddings
would be an extra moving part for a 3-day build. Chosen over
sentence-transformers because fastembed ships small ONNX models with no
PyTorch dependency, which matters on a free-tier host with limited RAM.

The model is loaded once per process (lazy singleton) since model load is the
expensive part; embedding a single short string afterwards is fast.
"""

from __future__ import annotations

from functools import lru_cache

from app.config import get_settings

EMBEDDING_DIM = 384


@lru_cache
def _get_embedder():
    from fastembed import TextEmbedding

    settings = get_settings()
    return TextEmbedding(model_name=settings.embedding_model_name)


def embed_text(text: str) -> list[float]:
    embedder = _get_embedder()
    (vector,) = list(embedder.embed([text]))
    return vector.tolist()


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    embedder = _get_embedder()
    return [vector.tolist() for vector in embedder.embed(texts)]

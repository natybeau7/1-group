import math

import httpx

from config import settings

GEMINI_EMBED_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
BATCH_SIZE = 50


def _normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector))
    if norm < 1e-12:
        return vector
    return [x / norm for x in vector]


def _require_api_key() -> str:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is required for embeddings.")
    return settings.gemini_api_key


def embed_passages(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    api_key = _require_api_key()
    model = settings.gemini_embedding_model
    url = f"{GEMINI_EMBED_BASE}/{model}:batchEmbedContents"
    vectors: list[list[float]] = []

    with httpx.Client(timeout=60.0) as client:
        for start in range(0, len(texts), BATCH_SIZE):
            batch = texts[start : start + BATCH_SIZE]
            payload = {
                "requests": [
                    {
                        "model": f"models/{model}",
                        "content": {"parts": [{"text": text}]},
                        "taskType": "RETRIEVAL_DOCUMENT",
                        "outputDimensionality": settings.embedding_dim,
                    }
                    for text in batch
                ]
            }
            response = client.post(
                url,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json=payload,
            )
            response.raise_for_status()
            for item in response.json()["embeddings"]:
                vectors.append(_normalize(item["values"]))

    return vectors


def embed_query(text: str) -> list[float]:
    api_key = _require_api_key()
    model = settings.gemini_embedding_model
    url = f"{GEMINI_EMBED_BASE}/{model}:embedContent"
    payload = {
        "model": f"models/{model}",
        "content": {"parts": [{"text": text}]},
        "taskType": "RETRIEVAL_QUERY",
        "outputDimensionality": settings.embedding_dim,
    }
    with httpx.Client(timeout=30.0) as client:
        response = client.post(
            url,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=payload,
        )
        response.raise_for_status()
    return _normalize(response.json()["embedding"]["values"])

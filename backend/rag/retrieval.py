from config import settings
from rag.embeddings import embed_query
from services.supabase import match_chunks


def retrieve(question: str, history: list[dict], k: int | None = None, max_distance: float | None = None) -> list[dict]:
    previous = next((item["content"] for item in reversed(history) if item.get("role") == "user"), "")
    query = f"{previous} {question}".strip()
    rows = match_chunks(embed_query(query), k if k is not None else settings.top_k)
    limit = settings.match_threshold if max_distance is None else max_distance
    return [row for row in rows if row.get("distance", 1) <= limit]

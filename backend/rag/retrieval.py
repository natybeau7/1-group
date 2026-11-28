from services.supabase import search_chunks


def retrieve_chunks(embedding: list[float], limit: int = 5) -> list[dict]:
    return search_chunks(embedding, limit)

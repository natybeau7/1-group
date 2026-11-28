import uuid

from supabase import create_client

from config import settings


def get_client():
    if not settings.supabase_url or not settings.supabase_key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_KEY are required.")
    return create_client(settings.supabase_url, settings.supabase_key)


def upload_document(filename: str, content: bytes) -> str:
    client = get_client()
    path = f"{uuid.uuid4()}-{filename}"
    client.storage.from_(settings.document_bucket).upload(
        path,
        content,
        file_options={"content-type": "application/pdf"},
    )
    return path


def create_document(filename: str, storage_path: str) -> dict:
    client = get_client()
    response = client.table("documents").insert(
        {"filename": filename, "storage_path": storage_path}
    ).execute()
    return response.data[0]


def insert_chunks(rows: list[dict]) -> None:
    client = get_client()
    client.table("document_chunks").insert(rows).execute()


def search_chunks(embedding: list[float], limit: int = 5) -> list[dict]:
    client = get_client()
    response = client.rpc(
        "match_document_chunks",
        {"query_embedding": embedding, "match_count": limit},
    ).execute()
    return response.data or []

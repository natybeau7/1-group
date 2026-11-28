from supabase import create_client

from config import settings

_client = None


def get_client():
    global _client
    if _client is None:
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required.")
        _client = create_client(settings.supabase_url, settings.supabase_service_role_key)
    return _client


def list_chunks(document_id: str) -> list[dict]:
    response = (
        get_client()
        .table("chunks")
        .select("id, page, content")
        .eq("document_id", document_id)
        .order("page")
        .execute()
    )
    return response.data or []


def list_documents() -> list[dict]:
    response = (
        get_client()
        .table("documents")
        .select("id, name, type, status, error, created_at")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def create_document(name: str, doc_type: str, file_path: str) -> dict:
    response = (
        get_client()
        .table("documents")
        .insert(
            {
                "name": name,
                "type": doc_type,
                "file_path": file_path,
                "status": "processing",
            }
        )
        .execute()
    )
    return response.data[0]


def upload_pdf(path: str, content: bytes) -> None:
    get_client().storage.from_(settings.supabase_bucket).upload(
        path,
        content,
        file_options={"content-type": "application/pdf"},
    )


def insert_chunks(rows: list[dict]) -> None:
    if not rows:
        return
    client = get_client()
    for start in range(0, len(rows), 50):
        client.table("chunks").insert(rows[start : start + 50]).execute()


def set_document_status(document_id: str, status: str, error: str | None = None) -> None:
    get_client().table("documents").update({"status": status, "error": error}).eq("id", document_id).execute()


def get_document(document_id: str) -> dict | None:
    response = get_client().table("documents").select("id, file_path").eq("id", document_id).limit(1).execute()
    rows = response.data or []
    return rows[0] if rows else None


def delete_document(document_id: str) -> bool:
    document = get_document(document_id)
    if not document:
        return False
    file_path = document.get("file_path")
    if file_path:
        get_client().storage.from_(settings.supabase_bucket).remove([file_path])
    get_client().table("documents").delete().eq("id", document_id).execute()
    return True


def match_chunks(embedding: list[float], match_count: int) -> list[dict]:
    response = get_client().rpc(
        "match_chunks",
        {"query_embedding": embedding, "match_count": match_count},
    ).execute()
    return response.data or []

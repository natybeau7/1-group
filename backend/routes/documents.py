import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from config import settings
from rag.chunk import chunk_text
from rag.embeddings import embed_passages
from rag.extract import extract_pages
from routes.admin import require_admin
from services.supabase import (
    create_document,
    delete_document,
    insert_chunks,
    list_chunks,
    list_documents,
    set_document_status,
    upload_pdf,
)

router = APIRouter(dependencies=[Depends(require_admin)])

DOCUMENT_TYPES = {"Exams", "Calendar", "Guidelines", "Announcement"}


@router.get("/documents")
def get_documents():
    try:
        return list_documents()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not list documents: {exc}") from exc


@router.get("/documents/{document_id}/chunks")
def get_chunks(document_id: str):
    try:
        return list_chunks(document_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not load embedded passages: {exc}") from exc


@router.post("/documents")
async def upload_document(file: UploadFile = File(...), type: str = Form(...)):
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF documents are supported.")
    if type not in DOCUMENT_TYPES:
        raise HTTPException(status_code=400, detail="Document type is not recognized.")

    pdf_bytes = await file.read()
    limit = settings.max_upload_mb * 1024 * 1024
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(pdf_bytes) > limit:
        raise HTTPException(status_code=400, detail=f"PDF must be {settings.max_upload_mb} MB or smaller.")

    document_id = None
    try:
        storage_path = f"{uuid.uuid4()}-{filename}"
        upload_pdf(storage_path, pdf_bytes)
        document = create_document(filename, type, storage_path)
        document_id = document["id"]
        chunks = chunk_text(
            extract_pages(pdf_bytes),
            size=settings.chunk_size,
            overlap=settings.chunk_overlap,
        )
        if not chunks:
            set_document_status(document_id, "failed", "No readable text was found in the PDF.")
            return {"id": document_id, "status": "failed"}

        vectors = embed_passages([chunk["content"] for chunk in chunks])
        insert_chunks(
            [
                {
                    "document_id": document_id,
                    "content": chunk["content"],
                    "page": chunk["page"],
                    "embedding": vector,
                }
                for chunk, vector in zip(chunks, vectors)
            ]
        )
        set_document_status(document_id, "indexed")
        return {"id": document_id, "status": "indexed"}
    except HTTPException:
        raise
    except Exception as exc:
        if document_id:
            set_document_status(document_id, "failed", str(exc))
        raise HTTPException(status_code=500, detail=f"Document processing failed: {exc}") from exc


@router.delete("/documents/{document_id}")
def remove_document(document_id: str):
    try:
        deleted = delete_document(document_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not delete document: {exc}") from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Document was not found.")
    return {"ok": True}

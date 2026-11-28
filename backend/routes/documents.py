from fastapi import APIRouter, File, HTTPException, UploadFile

from rag.chunk import chunk_text
from rag.embeddings import generate_embedding
from rag.extract import extract_pdf
from services.supabase import create_document, insert_chunks, upload_document


router = APIRouter()


@router.post("/upload")
async def upload_document_route(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF documents are supported.")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        storage_path = upload_document(file.filename, pdf_bytes)
        document = create_document(file.filename, storage_path)
        document_id = document["id"]
        pages = extract_pdf(pdf_bytes)
        chunks = chunk_text(pages)
        if not chunks:
            raise HTTPException(status_code=422, detail="No readable text was found in the PDF.")

        rows = []
        for chunk in chunks:
            rows.append(
                {
                    "document_id": document_id,
                    "content": chunk["content"],
                    "page_start": chunk["page_start"],
                    "page_end": chunk["page_end"],
                    "embedding": generate_embedding(chunk["content"]),
                }
            )
        insert_chunks(rows)
        return {"document_id": document_id, "chunk_count": len(rows)}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Document processing failed: {exc}") from exc

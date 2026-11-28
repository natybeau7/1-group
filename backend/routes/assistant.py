from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from rag.embeddings import generate_embedding
from rag.retrieval import retrieve_chunks
from services.addis_ai import answer_question, speech_to_text, text_to_speech


router = APIRouter()


@router.post("/ask")
def ask(question: str = Form(...)):
    if not question.strip():
        raise HTTPException(status_code=400, detail="Question is required.")

    try:
        embedding = generate_embedding(question)
        chunks = retrieve_chunks(embedding)
        result = answer_question(question, chunks)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Question answering failed: {exc}") from exc


@router.post("/voice")
async def voice(audio: UploadFile = File(...)):
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="The recorded audio is empty.")

    try:
        question = speech_to_text(audio_bytes, audio.content_type or "audio/webm")
        embedding = generate_embedding(question)
        chunks = retrieve_chunks(embedding)
        answer = answer_question(question, chunks)
        answer["question"] = question
        answer["audio"] = text_to_speech(answer["answer"])
        return answer
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice processing failed: {exc}") from exc

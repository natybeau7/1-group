import json

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from config import settings
from rag.retrieval import retrieve
from services.supabase import list_documents
from services.addis_ai import NOT_FOUND, REPLY_LANGUAGE, SYSTEM, complete, speak, speech_to_text

router = APIRouter()


class AskBody(BaseModel):
    question: str
    lang: str = "am"
    history: list[dict] = Field(default_factory=list)


def recent_history(history: list[dict]) -> list[dict]:
    cleaned = []
    for item in history:
        role = item.get("role")
        content = item.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            cleaned.append({"role": role, "content": content.strip()})
    keep = max(1, settings.history_turns) * 2
    return cleaned[-keep:]


def _is_not_found(answer: str) -> bool:
    if "NOT_FOUND" in answer:
        return True
    cleaned = answer.strip().strip(".!።").strip()
    return any(cleaned == value.strip().strip(".!።") for value in NOT_FOUND.values())


def answer_from_documents(question: str, lang: str, history: list[dict]) -> dict:
    language = lang if lang in NOT_FOUND else "am"
    turns = recent_history(history)
    chunks = retrieve(question, turns)
    if not chunks:
        return {"answer": NOT_FOUND[language], "sources": [], "found": False}

    context = "\n\n".join(
        f"[Source: {chunk.get('name', 'document')} ({chunk.get('type') or 'document'}) page {chunk.get('page')}]\n{chunk.get('content', '')}"
        for chunk in chunks
    )
    system = SYSTEM.format(context=context, reply_language=REPLY_LANGUAGE[language])
    answer = complete(system, turns, question, language)
    if _is_not_found(answer):
        return {"answer": NOT_FOUND[language], "sources": [], "found": False}

    sources = [
        {
            "name": chunk.get("name", "document"),
            "type": chunk.get("type"),
            "page": chunk.get("page"),
            "content": chunk.get("content", ""),
        }
        for chunk in chunks
    ]
    return {"answer": answer, "sources": sources, "found": True}


@router.post("/ask")
def ask(body: AskBody):
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question is required.")
    language = body.lang if body.lang in NOT_FOUND else "am"
    try:
        result = answer_from_documents(question, language, body.history)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Question answering failed: {exc}") from exc

    result["audio_b64"] = None
    result["mime"] = None
    if language != "en":
        try:
            result["audio_b64"], result["mime"] = speak(result["answer"], language)
        except Exception:
            pass
    return result


@router.post("/voice")
def voice(
    audio: UploadFile = File(...),
    lang: str = Form("am"),
    history: str = Form("[]"),
):
    # Sync def on purpose: STT/TTS/ONNX are blocking, so run in the threadpool
    # instead of freezing the event loop for every other request.
    audio_bytes = audio.file.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="The recorded audio is empty.")
    try:
        history_items = json.loads(history or "[]")
        if not isinstance(history_items, list):
            raise ValueError("history must be a list")
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="History must be a JSON list.") from exc

    language = lang if lang in NOT_FOUND else "am"
    try:
        transcript = speech_to_text(audio_bytes, audio.content_type or "audio/webm", language)
        result = answer_from_documents(transcript, language, history_items)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice processing failed: {exc}") from exc

    audio_b64 = None
    mime = None
    if language != "en":
        try:
            audio_b64, mime = speak(result["answer"], language)
        except Exception:
            audio_b64 = None
            mime = None

    return {
        "transcript": transcript,
        "answer": result["answer"],
        "audio_b64": audio_b64,
        "mime": mime,
        "found": result["found"],
        "sources": result["sources"],
    }


@router.get("/documents")
def indexed_documents():
    try:
        rows = list_documents()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not list documents: {exc}") from exc
    return [
        {"name": row["name"], "type": row.get("type"), "created_at": row.get("created_at")}
        for row in rows
        if row.get("status") == "indexed"
    ]


@router.get("/welcome")
def welcome(lang: str = "am"):
    language = lang if lang in NOT_FOUND else "am"
    text = {
        "am": "ሰላም። እኔ የሀዋሳ ዩኒቨርሲቲ የሰነድ ረዳት ነኝ። ስለ ፈተና፣ የትምህርት ቀን መቁጠሪያ፣ መመሪያ እና ማስታወቂያ መጠየቅ ይችላሉ።",
        "en": "Hello. I am the Hawassa University document assistant. You can ask about exams, the academic calendar, guidelines, and announcements.",
    }[language]
    audio_b64, mime = None, None
    if language != "en":
        try:
            audio_b64, mime = speak(text, language)
        except Exception:
            audio_b64, mime = None, None
    return {"answer": text, "audio_b64": audio_b64, "mime": mime}

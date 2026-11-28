import base64

import httpx

from config import settings


def _headers() -> dict:
    if not settings.addis_ai_api_key:
        raise RuntimeError("ADDIS_AI_API_KEY is required.")
    return {
        "Authorization": f"Bearer {settings.addis_ai_api_key}",
        "Accept": "application/json",
    }


def _post(path: str, json: dict | None = None, files: dict | None = None) -> httpx.Response:
    if not settings.addis_ai_base_url:
        raise RuntimeError("ADDIS_AI_BASE_URL is required.")
    response = httpx.post(
        f"{settings.addis_ai_base_url}{path}",
        headers=_headers(),
        json=json,
        files=files,
        timeout=60,
    )
    response.raise_for_status()
    return response


def generate_embeddings(text: str) -> list[float]:
    response = _post(settings.addis_ai_embeddings_path, {"text": text})
    data = response.json()
    embedding = data.get("embedding") or data.get("data", [{}])[0].get("embedding")
    if not isinstance(embedding, list):
        raise RuntimeError(
            "Addis AI embedding endpoint response did not contain an embedding array."
        )
    return embedding


def speech_to_text(audio: bytes, content_type: str) -> str:
    response = _post(
        settings.addis_ai_stt_path,
        files={"audio": ("recording", audio, content_type)},
    )
    data = response.json()
    text = data.get("text") or data.get("transcript")
    if not text:
        raise RuntimeError("Addis AI STT returned no transcript.")
    return text


def answer_question(question: str, chunks: list[dict]) -> dict:
    if not chunks:
        return {
            "answer": "The answer was not found in the uploaded university documents.",
            "sources": [],
        }

    context = "\n\n".join(
        f"[Source: {chunk['filename']} page {chunk['page_start']}]\n{chunk['content']}"
        for chunk in chunks
    )
    response = _post(
        settings.addis_ai_llm_path,
        {
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Answer only in Amharic using the supplied university document "
                        "context. Cite the document name and page number for each fact. "
                        "If the context does not contain the answer, say clearly that "
                        "the information was not found in the documents."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion:\n{question}",
                },
            ]
        },
    )
    data = response.json()
    answer = data.get("answer") or data.get("text") or data.get("choices", [{}])[0].get("message", {}).get("content")
    if not answer:
        raise RuntimeError("Addis AI LLM returned no answer.")

    sources = [
        {
            "filename": chunk["filename"],
            "page": chunk["page_start"],
            "content": chunk["content"],
        }
        for chunk in chunks
    ]
    return {"answer": answer, "sources": sources}


def text_to_speech(text: str) -> str:
    response = _post(settings.addis_ai_tts_path, {"text": text})
    content_type = response.headers.get("content-type", "")
    if "application/json" in content_type:
        data = response.json()
        audio = data.get("audio") or data.get("base64")
        if not audio:
            raise RuntimeError("Addis AI TTS returned no audio.")
        return f"data:audio/mpeg;base64,{audio}"

    encoded = base64.b64encode(response.content).decode("ascii")
    return f"data:audio/mpeg;base64,{encoded}"

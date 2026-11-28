import base64
import os
import re
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import httpx
from addisai import AddisAI

from config import settings

_client: AddisAI | None = None
_client_lock = threading.Lock()

# TTS is optional. The Addis TTS endpoint can block ~95s (SDK timeout floor),
# so we run it under our own hard deadline, with a separate client so a stuck
# TTS call can never block chat/STT, and a circuit breaker after a failure.
_tts_client: AddisAI | None = None
_tts_pool = None
_tts_blocked_until = 0.0
TTS_DEADLINE_SECONDS = 8.0
TTS_COOLDOWN_SECONDS = 300.0
_tts_cache: dict[tuple[str, str], bytes] = {}

NOT_FOUND = {
    "en": "I couldn't find that in the available university documents.",
    "am": "ይህንን መረጃ በተገኙት የዩኒቨርሲቲ ሰነዶች ውስጥ አላገኘሁም።",
}

SYSTEM = """You are a voice assistant for university students, many of whom are visually impaired.
Answer ONLY using the CONTEXT below. If the answer is not in the CONTEXT, reply exactly: NOT_FOUND.
Never guess dates, times, rooms or grades. Keep answers short (1-3 sentences), easy to hear when spoken aloud.
No markdown, no bullet points, no symbols.
LANGUAGE RULE: write your whole answer ONLY in {reply_language}, whatever language the question or the CONTEXT uses. Translate facts from the CONTEXT when needed.

CONTEXT:
{context}"""

REPLY_LANGUAGE = {
    "am": "Amharic (አማርኛ, Ethiopic script)",
    "en": "English",
}


def client() -> AddisAI:
    global _client
    if _client is None:
        if not settings.addis_api_key:
            raise RuntimeError("ADDIS_API_KEY is required.")
        # Short timeout: a hung provider call must never wedge a request for minutes.
        _client = AddisAI(api_key=settings.addis_api_key, timeout=25, max_retries=1)
    return _client


def chat_language(lang: str) -> str:
    if lang in {"am", "om", "ti"}:
        return lang
    return "am"


def voice_for(_lang: str) -> tuple[str, str]:
    # Addis AI has no English voice; English is spoken by the browser instead.
    return settings.addis_voice_id_am or "am-hamen", "am"


def to_wav(audio: bytes, content_type: str) -> bytes:
    kind = (content_type or "").lower()
    if "wav" in kind:
        return audio
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "input.bin"
        target = Path(tmp) / "speech.wav"
        source.write_bytes(audio)
        completed = subprocess.run(
            ["ffmpeg", "-y", "-i", str(source), "-ar", "16000", "-ac", "1", str(target)],
            capture_output=True,
        )
        if completed.returncode != 0 or not target.exists():
            return audio
        return target.read_bytes()


def speech_to_text(audio: bytes, content_type: str, lang: str) -> str:
    wav = to_wav(audio, content_type)
    handle = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    try:
        handle.write(wav)
        handle.close()
        with open(handle.name, "rb") as audio_file:
            with _client_lock:
                result = client().speech.transcribe(audio=audio_file, language=lang if lang in {"am", "en", "om"} else "am")
    finally:
        os.unlink(handle.name)
    text = result.get("text") if isinstance(result, dict) else None
    if not text:
        raise RuntimeError("Addis AI speech recognition returned no transcript.")
    return text.strip()


def _complete_addis(system: str, messages: list[dict], lang: str) -> str:
    options = {} if lang == "en" else {"language": chat_language(lang)}
    with _client_lock:
        result = client().chat.completions.create(
            system=system,
            messages=messages,
            temperature=0.2,
            **options,
        )
    content = result["choices"][0]["message"]["content"]
    if not content:
        raise RuntimeError("Addis AI chat returned no answer.")
    return content.strip()


def _complete_gemini(system: str, messages: list[dict]) -> str:
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [
            {
                "role": "model" if item["role"] == "assistant" else "user",
                "parts": [{"text": item["content"]}],
            }
            for item in messages
        ],
        "generationConfig": {"temperature": 0.2},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
    response = None
    for attempt in range(4):
        response = httpx.post(
            url,
            headers={"x-goog-api-key": settings.gemini_api_key},
            json=payload,
            timeout=30,
        )
        if response.status_code not in (429, 500, 503):
            break
        time.sleep(1.5 * (attempt + 1))
    response.raise_for_status()
    parts = response.json()["candidates"][0]["content"]["parts"]
    content = "".join(part.get("text", "") for part in parts).strip()
    if not content:
        raise RuntimeError("Gemini returned no answer.")
    return content


def _script(text: str) -> str:
    ethiopic = len(re.findall(r"[\u1200-\u137F]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    return "am" if ethiopic > latin else "en"


def _match_language(answer: str, lang: str) -> str:
    """Make sure the answer is written in the language the student selected."""
    if lang not in {"am", "en"} or _script(answer) == lang:
        return answer
    source = "am" if lang == "en" else "en"
    with _client_lock:
        translated = client().translate.create(text=answer, source=source, target=lang)["text"]
    return translated.strip() or answer


def complete(system: str, history: list[dict], question: str, lang: str) -> str:
    messages = [*history, {"role": "user", "content": question}]
    try:
        return _match_language(_complete_addis(system, messages, lang), lang)
    except Exception as addis_error:
        if not settings.gemini_api_key:
            raise
        try:
            return _complete_gemini(system, messages)
        except Exception as gemini_error:
            raise RuntimeError(
                f"Addis AI failed ({addis_error}) and Gemini backup failed ({gemini_error})."
            ) from gemini_error


EDGE_VOICES = {
    "am": "am-ET-MekdesNeural",
    "en": "en-US-AriaNeural",
}


def _edge_tts(text: str, lang: str) -> bytes:
    """Neural TTS via Microsoft Edge's free endpoint. Fast and has Amharic voices."""
    import asyncio

    import edge_tts

    voice = EDGE_VOICES.get(lang, EDGE_VOICES["am"])

    async def _run() -> bytes:
        buffer = bytearray()
        async for chunk in edge_tts.Communicate(text, voice).stream():
            if chunk["type"] == "audio":
                buffer.extend(chunk["data"])
        return bytes(buffer)

    last_error: Exception | None = None
    for attempt in range(3):
        try:
            audio = asyncio.run(_run())
            if audio:
                return audio
        except Exception as exc:  # transient "NoAudioReceived" / rate limits
            last_error = exc
        if attempt < 2:
            time.sleep(0.8 * (attempt + 1))
    if last_error is not None:
        raise last_error
    return b""


def speak(text: str, lang: str) -> tuple[str, str]:
    global _tts_client, _tts_pool, _tts_blocked_until

    if _tts_pool is None:
        from concurrent.futures import ThreadPoolExecutor

        _tts_pool = ThreadPoolExecutor(max_workers=3, thread_name_prefix="tts")

    from concurrent.futures import TimeoutError as FutureTimeout

    cache_key = (lang, text)
    cached = _tts_cache.get(cache_key)
    if cached:
        return base64.b64encode(cached).decode("ascii"), "audio/mpeg"

    # Primary: Edge neural TTS (Addis TTS has been returning 5xx / hanging).
    edge_future = _tts_pool.submit(_edge_tts, text, lang)
    try:
        audio = edge_future.result(timeout=25)
        if audio:
            if len(_tts_cache) >= 128:
                _tts_cache.clear()
            _tts_cache[cache_key] = audio
            return base64.b64encode(audio).decode("ascii"), "audio/mpeg"
    except FutureTimeout:
        pass
    except Exception:
        pass

    # Fallback: Addis TTS, with a hard deadline and a cooldown after failures.
    if time.monotonic() < _tts_blocked_until:
        raise RuntimeError("Text-to-speech is temporarily unavailable.")

    if _tts_client is None:
        _tts_client = AddisAI(api_key=settings.addis_api_key, timeout=TTS_DEADLINE_SECONDS, max_retries=0)

    voice_id, voice_lang = voice_for(lang)

    def _generate():
        return _tts_client.voice.generate(
            voice_id=voice_id,
            text=text,
            language=voice_lang,
            output_format="mp3_44100",
        )

    future = _tts_pool.submit(_generate)
    try:
        clip = future.result(timeout=TTS_DEADLINE_SECONDS)
    except FutureTimeout as exc:
        _tts_blocked_until = time.monotonic() + TTS_COOLDOWN_SECONDS
        raise RuntimeError("Text-to-speech timed out; using on-screen text.") from exc
    except Exception:
        _tts_blocked_until = time.monotonic() + TTS_COOLDOWN_SECONDS
        raise

    encoded = base64.b64encode(clip.content()).decode("ascii")
    return encoded, "audio/mpeg"

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_key: str = os.getenv("SUPABASE_KEY", "")
    addis_ai_api_key: str = os.getenv("ADDIS_AI_API_KEY", "")
    addis_ai_base_url: str = os.getenv("ADDIS_AI_BASE_URL", "").rstrip("/")
    addis_ai_stt_path: str = os.getenv("ADDIS_AI_STT_PATH", "/stt")
    addis_ai_embeddings_path: str = os.getenv("ADDIS_AI_EMBEDDINGS_PATH", "/embeddings")
    addis_ai_llm_path: str = os.getenv("ADDIS_AI_LLM_PATH", "/chat")
    addis_ai_tts_path: str = os.getenv("ADDIS_AI_TTS_PATH", "/tts")
    document_bucket: str = os.getenv("SUPABASE_DOCUMENT_BUCKET", "university-documents")


settings = Settings()

from pathlib import Path

import numpy as np

import threading

from config import settings

MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "multilingual-e5-small"
MODEL_FILE = "model_qint8_avx512_vnni.onnx"
MAX_TOKENS = 512

_session = None
_tokenizer = None
_load_lock = threading.Lock()


def _load():
    global _session, _tokenizer
    if _session is not None:
        return _session, _tokenizer
    with _load_lock:
        if _session is not None:
            return _session, _tokenizer
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        repo = settings.embedding_model
        tokenizer_path = MODEL_DIR / "tokenizer.json"
        model_path = MODEL_DIR / "onnx" / MODEL_FILE
        if not tokenizer_path.exists():
            hf_hub_download(repo, "tokenizer.json", local_dir=MODEL_DIR)
        if not model_path.exists():
            hf_hub_download(repo, f"onnx/{MODEL_FILE}", local_dir=MODEL_DIR)

        _tokenizer = Tokenizer.from_file(str(tokenizer_path))
        _tokenizer.enable_truncation(max_length=MAX_TOKENS)
        _tokenizer.enable_padding(pad_id=_tokenizer.token_to_id("<pad>") or 1, pad_token="<pad>")
        _session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
    return _session, _tokenizer


def _encode(texts: list[str]) -> list[list[float]]:
    session, tokenizer = _load()
    encodings = tokenizer.encode_batch(texts)
    input_ids = np.array([item.ids for item in encodings], dtype=np.int64)
    attention_mask = np.array([item.attention_mask for item in encodings], dtype=np.int64)
    names = {item.name for item in session.get_inputs()}
    feed = {"input_ids": input_ids, "attention_mask": attention_mask}
    if "token_type_ids" in names:
        feed["token_type_ids"] = np.zeros_like(input_ids)
    hidden = session.run(None, feed)[0]
    mask = attention_mask[:, :, None].astype(np.float32)
    pooled = (hidden * mask).sum(axis=1) / np.clip(mask.sum(axis=1), 1e-9, None)
    norms = np.linalg.norm(pooled, axis=1, keepdims=True)
    return (pooled / np.clip(norms, 1e-12, None)).tolist()


def embed_passages(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors: list[list[float]] = []
    for start in range(0, len(texts), 16):
        batch = [f"passage: {text}" for text in texts[start : start + 16]]
        vectors.extend(_encode(batch))
    return vectors


def embed_query(text: str) -> list[float]:
    return _encode([f"query: {text}"])[0]

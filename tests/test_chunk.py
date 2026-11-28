import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from rag.chunk import chunk_text


def test_chunks_keep_page_metadata():
    chunks = chunk_text([(7, "A short university calendar paragraph.")])

    assert len(chunks) == 1
    assert chunks[0]["page"] == 7
    assert "university calendar" in chunks[0]["content"]


def test_empty_pages_do_not_create_chunks():
    assert chunk_text([]) == []


def test_overlap_advances_through_long_text():
    chunks = chunk_text([(1, "word " * 400)], size=100, overlap=20)

    assert len(chunks) > 1
    assert all(chunk["page"] == 1 for chunk in chunks)

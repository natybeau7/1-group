from backend.rag.chunk import chunk_text


def test_chunks_keep_page_metadata():
    chunks = chunk_text([{"page": 7, "text": "A short university calendar paragraph."}])

    assert len(chunks) == 1
    assert chunks[0]["page_start"] == 7
    assert chunks[0]["page_end"] == 7
    assert "university calendar" in chunks[0]["content"]


def test_empty_pages_do_not_create_chunks():
    assert chunk_text([]) == []

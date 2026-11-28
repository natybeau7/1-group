def chunk_text(pages: list[tuple[int, str]], size: int = 800, overlap: int = 150) -> list[dict]:
    chunks = []
    step = max(1, size - overlap)
    for page_no, text in pages:
        text = " ".join(text.split())
        index = 0
        while index < len(text):
            piece = text[index : index + size]
            if piece.strip():
                chunks.append({"page": page_no, "content": piece.strip()})
            index += step
    return chunks

def chunk_text(pages: list[dict], chunk_size: int = 900, overlap: int = 150) -> list[dict]:
    chunks = []

    for page in pages:
        text = " ".join(page["text"].split())
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            content = text[start:end].strip()
            if content:
                chunks.append(
                    {
                        "content": content,
                        "page_start": page["page"],
                        "page_end": page["page"],
                    }
                )
            start = end - overlap if end < len(text) else end

    return chunks

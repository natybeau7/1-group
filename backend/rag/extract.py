import fitz


def extract_pages(pdf_bytes: bytes) -> list[tuple[int, str]]:
    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        return [(index + 1, page.get_text()) for index, page in enumerate(document)]
    finally:
        document.close()

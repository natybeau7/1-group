from services.addis_ai import generate_embeddings


def generate_embedding(text: str) -> list[float]:
    return generate_embeddings(text)

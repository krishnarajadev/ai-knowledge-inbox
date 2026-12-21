import math
import models

from services.embedding_service import generate_embedding


def cosine_similarity(vector1, vector2):

    if len(vector1) != len(vector2):
        return 0.0

    dot_product = sum(
        a * b for a, b in zip(vector1, vector2)
    )

    norm1 = math.sqrt(sum(a * a for a in vector1))
    norm2 = math.sqrt(sum(b * b for b in vector2))

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return dot_product / (norm1 * norm2)


def search_chunks(db, question, top_k=3):

    question_embedding = generate_embedding(
        question,
        is_query=True
    )

    chunks = db.query(models.KnowledgeChunk).all()

    results = []

    for chunk in chunks:

        if not chunk.embedding:
            continue

        score = cosine_similarity(
            question_embedding,
            chunk.embedding
        )

        results.append({
            "chunk_id": chunk.id,
            "item_id": chunk.item_id,
            "content": chunk.content,
            "score": score
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]
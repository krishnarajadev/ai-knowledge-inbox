from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database import SessionLocal
from services.search_service import search_chunks
from services.ai_service import generate_answer

router = APIRouter(
    prefix="/api",
    tags=["AI Search"]
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


@router.post("/ask")
def ask_question(request: AskRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    db = SessionLocal()

    try:
        chunks = search_chunks(db, question)

        if not chunks:
            return {
                "question": question,
                "answer": "No relevant information found.",
                "sources": []
            }

        answer = generate_answer(question, chunks)

        sources = []

        for chunk in chunks:
            sources.append({
                "chunk_id": chunk["chunk_id"],
                "item_id": chunk["item_id"],
                "content": chunk["content"],
                "score": float(chunk["score"])
            })

        return {
            "question": question,
            "answer": answer,
            "sources": sources
        }

    finally:
        db.close()
import logging
import httpx

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from database import Base, engine, get_db

from services.url_service import extract_url_content
from services.chunk_service import chunk_text
from services.embedding_service import generate_embedding

import models
import schemas

from routers.ask import router as ask_router
from routers.documents import router as document_router


# =====================================
# LOGGER
# =====================================

logger = logging.getLogger("knowledge_inbox")


# =====================================
# CREATE DATABASE TABLES
# =====================================

Base.metadata.create_all(bind=engine)


# =====================================
# CREATE FASTAPI APP
# =====================================

app = FastAPI(
    title="AI Knowledge Inbox",
    description="AI Powered Knowledge Management System",
    version="1.0.0"
)


# =====================================
# INCLUDE ROUTERS
# =====================================

app.include_router(ask_router)

app.include_router(document_router)


# =====================================
# HOME API
# =====================================

@app.get("/")
def home():

    return {
        "message": "AI Knowledge Inbox",
        "status": "running",
        "version": "1.0.0"
    }


# =====================================
# KNOWLEDGE INGESTION API
# =====================================

@app.post(
    "/api/ingest",
    response_model=schemas.KnowledgeResponse,
    status_code=201,
    include_in_schema=False
)
@app.post(
    "/ingest",
    response_model=schemas.KnowledgeResponse,
    status_code=201
)
def ingest(
    data: schemas.KnowledgeCreate,
    db: Session = Depends(get_db)
):

    content = data.content.strip()

    url = None

    # Website URL extraction
    if data.source_type == "url":

        url = content

        try:

            content = extract_url_content(url)

        except ValueError as e:

            raise HTTPException(
                status_code=400,
                detail=str(e)
            )

        except (httpx.HTTPError, OSError):

            raise HTTPException(
                status_code=502,
                detail="Unable to fetch website content"
            )

    # Validate content
    if not content or not content.strip():

        raise HTTPException(
            status_code=400,
            detail="Content cannot be empty"
        )

    # Create text chunks
    chunks = chunk_text(content)

    if not chunks:

        raise HTTPException(
            status_code=400,
            detail="No valid chunks found"
        )

    if len(chunks) > 20:

        raise HTTPException(
            status_code=413,
            detail="Document is too large"
        )

    # Generate embeddings
    try:

        embeddings = [
            generate_embedding(chunk)
            for chunk in chunks
        ]

    except Exception:

        logger.warning(
            "embedding_generation_failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Embedding service unavailable"
        )

    # Store knowledge in database
    try:

        item = models.KnowledgeItem(
            source_type=data.source_type,
            content=content,
            url=url
        )

        db.add(item)

        db.flush()

        # Store chunks
        for index, chunk in enumerate(chunks):

            knowledge_chunk = models.KnowledgeChunk(
                item_id=item.id,
                chunk_index=index,
                content=chunk,
                embedding=embeddings[index]
            )

            db.add(knowledge_chunk)

        db.commit()

        db.refresh(item)

        return item

    except Exception:

        db.rollback()

        logger.exception(
            "knowledge_ingestion_failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to save knowledge item"
        )


# =====================================
# GET ALL KNOWLEDGE ITEMS
# =====================================

@app.get(
    "/api/items",
    response_model=list[schemas.KnowledgeResponse],
    include_in_schema=False
)
@app.get(
    "/items",
    response_model=list[schemas.KnowledgeResponse]
)
def get_items(
    db: Session = Depends(get_db)
):

    items = db.query(
        models.KnowledgeItem
    ).order_by(
        models.KnowledgeItem.id.desc()
    ).all()

    return items
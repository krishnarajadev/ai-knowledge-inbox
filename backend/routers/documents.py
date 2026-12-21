import logging

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from database import get_db

from services.document_service import (
    extract_document,
    MAX_FILE_SIZE
)

from services.chunk_service import chunk_text
from services.embedding_service import generate_embedding

import models


logger = logging.getLogger("documents")

router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"]
)

MAX_CHUNKS = 20


# =====================================
# DOCUMENT UPLOAD
# =====================================

@router.post("/upload", status_code=201)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="Please select a file."
        )

    file_data = file.file.read(
        MAX_FILE_SIZE + 1
    )

    if len(file_data) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 10 MB."
        )

    # Extract file information
    try:

        document = extract_document(
            file.filename,
            file_data
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Unable to read document."
        )

    filename = " ".join(
        document["filename"].split()
    )[:255]

    prepared_chunks = []

    # Prepare document chunks
    for page in document["pages"]:

        page_chunks = chunk_text(
            page["text"]
        )

        for chunk in page_chunks:

            if not chunk.strip():
                continue

            source_header = f"File: {filename}"

            if page["page_number"] is not None:

                source_header += (
                    f" | Page: {page['page_number']}"
                )

            prepared_chunks.append(
                source_header + "\n" + chunk
            )

            if len(prepared_chunks) > MAX_CHUNKS:

                raise HTTPException(
                    status_code=413,
                    detail=(
                        "Document exceeds 20 chunks. "
                        "Please upload a smaller document."
                    )
                )

    if not prepared_chunks:

        raise HTTPException(
            status_code=400,
            detail="No readable content found."
        )

    # Generate embeddings
    try:

        embeddings = [
            generate_embedding(chunk)
            for chunk in prepared_chunks
        ]

    except Exception:

        logger.warning(
            "document_embedding_failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Embedding service unavailable."
        )

    # Save document into database
    try:

        item = models.KnowledgeItem(
            source_type=document["file_type"].lstrip("."),
            content=document["content"],
            url=None
        )

        db.add(item)
        db.flush()

        item_id = item.id

        metadata = models.KnowledgeDocument(
            item_id=item_id,
            filename=filename,
            file_type=document["file_type"],
            file_size=len(file_data)
        )

        db.add(metadata)

        # Save document chunks
        for index, chunk in enumerate(
            prepared_chunks
        ):

            record = models.KnowledgeChunk(
                item_id=item_id,
                chunk_index=index,
                content=chunk,
                embedding=embeddings[index]
            )

            db.add(record)

        db.commit()

    except Exception:

        db.rollback()

        logger.exception(
            "document_save_failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to save document."
        )

    return {
        "message": "Document uploaded successfully",
        "id": item_id,
        "filename": filename,
        "file_type": document["file_type"],
        "chunks": len(prepared_chunks),
        "status": "ready"
    }


# =====================================
# DOCUMENT LIBRARY
# =====================================

@router.get("")
def list_documents(
    db: Session = Depends(get_db)
):

    records = db.query(
        models.KnowledgeItem,
        models.KnowledgeDocument
    ).outerjoin(
        models.KnowledgeDocument,
        models.KnowledgeDocument.item_id
        == models.KnowledgeItem.id
    ).order_by(
        models.KnowledgeItem.id.desc()
    ).all()

    results = []

    for item, document in records:

        filename = (
            document.filename
            if document
            else item.url or f"Knowledge item {item.id}"
        )

        results.append({
            "id": item.id,
            "filename": filename,
            "file_type": (
                document.file_type
                if document
                else item.source_type
            ),
            "file_size": (
                document.file_size
                if document
                else None
            ),
            "created_at": item.created_at,
            "status": "ready"
        })

    return results


# =====================================
# DOCUMENT DELETE
# =====================================

@router.delete("/{item_id}")
def delete_document(
    item_id: int,
    db: Session = Depends(get_db)
):

    item = db.query(
        models.KnowledgeItem
    ).filter(
        models.KnowledgeItem.id == item_id
    ).first()

    if not item:

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    try:

        # Delete document chunks
        db.query(
            models.KnowledgeChunk
        ).filter(
            models.KnowledgeChunk.item_id == item_id
        ).delete(
            synchronize_session=False
        )

        # Delete file metadata
        db.query(
            models.KnowledgeDocument
        ).filter(
            models.KnowledgeDocument.item_id == item_id
        ).delete(
            synchronize_session=False
        )

        # Delete original knowledge item
        db.delete(item)

        db.commit()

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete document."
        )

    return {
        "message": "Document deleted successfully",
        "id": item_id
    }
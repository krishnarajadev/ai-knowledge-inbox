from sqlalchemy import Column, Integer, String, Text, DateTime, func, ForeignKey, JSON
from database import Base


class KnowledgeItem(Base):

    __tablename__= "knowledge_items"

    id = Column(Integer, primary_key=True, index=True)
    source_type = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    url = Column(String(2048), nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class KnowledgeChunk(Base):

    __tablename__= "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)

    item_id = Column(
        Integer,
        ForeignKey("knowledge_items.id"),
        nullable=False,
        index=True
    )

    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(JSON, nullable=True)

class KnowledgeDocument(Base):

    __tablename__ = "knowledge_documents"

    item_id = Column(
        Integer,
        ForeignKey("knowledge_items.id"),
        primary_key=True
    )

    filename = Column(
        String(255),
        nullable=False
    )

    file_type = Column(
        String(20),
        nullable=False
    )

    file_size = Column(
        Integer,
        nullable=False
    )
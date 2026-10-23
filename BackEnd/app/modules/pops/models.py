from sqlalchemy import Column, Integer, String, Text, UniqueConstraint
from pgvector.sqlalchemy import Vector

from app.modules.pops.embeddings import EMBEDDING_DIMENSIONS
from app.shared.db import Base


class PopChunk(Base):
    __tablename__ = "pop_chunks"
    __table_args__ = (
        UniqueConstraint("document_name", "chunk_index", name="uq_pop_chunk"),
    )

    id = Column(Integer, primary_key=True)
    document_name = Column(String(255), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(EMBEDDING_DIMENSIONS), nullable=False)

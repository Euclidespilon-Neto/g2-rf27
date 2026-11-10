import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import deferred, relationship

from app.modules.areas.models import Area
from app.modules.people.models import Employee
from app.modules.pops.embeddings import EMBEDDING_DIMENSIONS
from app.shared.db import Base


class DocumentCategory(Base):
    """Categorias cadastradas pelo RH; o documento escolhe uma da lista."""

    __tablename__ = "document_categories"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(80), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(150), nullable=False)
    area_id = Column(
        String, ForeignKey("areas.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    category_id = Column(
        String, ForeignKey("document_categories.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    file_name = Column(String(255), nullable=False)
    content_type = Column(String(120), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    # O arquivo original fica guardado para download; só é lido quando pedido.
    content = deferred(Column(LargeBinary, nullable=False))
    chunk_count = Column(Integer, nullable=False, default=0)
    uploaded_by_id = Column(String, nullable=True)
    # pending_supervisor, pending_manager, published ou rejected.
    status = Column(String(20), nullable=False, default="published")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    area = relationship(Area, lazy="joined")
    category = relationship(DocumentCategory, lazy="joined")
    uploaded_by = relationship(
        Employee, primaryjoin="foreign(Document.uploaded_by_id) == Employee.id", lazy="joined"
    )
    chunks = relationship(
        "DocumentChunk", cascade="all, delete-orphan"
    )
    reviews = relationship(
        "DocumentReview",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="DocumentReview.created_at",
    )


class DocumentReview(Base):
    """Trilha da aprovação: envio, aprovações e devoluções."""

    __tablename__ = "document_reviews"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(
        String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_id = Column(String, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    # submitted, approved ou rejected
    action = Column(String(20), nullable=False)
    # Situação do documento quando a ação aconteceu.
    stage = Column(String(20), nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    reviewer = relationship(Employee, lazy="joined")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="uq_document_chunk"),
    )

    id = Column(Integer, primary_key=True)
    document_id = Column(
        String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(EMBEDDING_DIMENSIONS), nullable=False)

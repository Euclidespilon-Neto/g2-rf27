import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.modules.areas.models import Area
from app.modules.people.models import Employee
from app.shared.db import Base


class ProcedureCategory(Base):
    """Categorias cadastradas pelo RH; quem escreve só escolhe na lista."""

    __tablename__ = "procedure_categories"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(80), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Procedure(Base):
    __tablename__ = "procedures"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(180), nullable=False)
    summary = Column(String(300), nullable=True)
    # Texto antigo; desde o cadastro de categorias, vale category_id.
    category = Column(String(80), nullable=True)
    category_id = Column(
        String, ForeignKey("procedure_categories.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    # Sem área: vale para a organização inteira.
    area_id = Column(
        String, ForeignKey("areas.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # draft, pending_supervisor, pending_manager, published ou rejected
    status = Column(String(20), nullable=False, default="draft")
    content = Column(Text, nullable=False)
    version = Column(Integer, nullable=False, default=1)
    created_by_id = Column(
        String, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    updated_by_id = Column(
        String, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    area = relationship(Area, lazy="joined")
    updated_by = relationship(Employee, foreign_keys=[updated_by_id], lazy="joined")
    created_by = relationship(Employee, foreign_keys=[created_by_id], lazy="joined")
    category_ref = relationship(ProcedureCategory, lazy="joined")
    reviews = relationship(
        "ProcedureReview",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="ProcedureReview.created_at",
    )


class ProcedureReview(Base):
    """Trilha do fluxo: envio, aprovações e devoluções."""

    __tablename__ = "procedure_reviews"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    procedure_id = Column(
        String, ForeignKey("procedures.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_id = Column(String, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    # submitted, approved ou rejected
    action = Column(String(20), nullable=False)
    # Situação do procedimento quando a ação aconteceu.
    stage = Column(String(20), nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    reviewer = relationship(Employee, lazy="joined")

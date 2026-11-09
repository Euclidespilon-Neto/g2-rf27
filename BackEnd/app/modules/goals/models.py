
import uuid
from datetime import date, datetime

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
)
from app.shared.db import Base


class Goal(Base):
    __tablename__ = "goals"

    id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    employee_id = Column(
        String,
        ForeignKey("employees.id"),
        nullable=False,
        index=True,
    )
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    target_value = Column(Float, nullable=False)
    current_value = Column(Float, default=0.0, nullable=False)
    unit = Column(String(50), nullable=True)
    start_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    status = Column(String(20), default="active", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    # Aceite digital: a meta só vale depois que o dono aceita.
    accepted_at = Column(DateTime, nullable=True)


class GoalProgressRequest(Base):
    """Progresso informado pelo dono da meta; só vale depois de aprovado."""

    __tablename__ = "goal_progress_requests"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    goal_id = Column(
        String, ForeignKey("goals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requested_by_id = Column(String, ForeignKey("employees.id"), nullable=False)
    previous_value = Column(Float, nullable=False)
    requested_value = Column(Float, nullable=False)
    note = Column(Text, nullable=True)
    # pending, approved ou rejected
    status = Column(String(20), default="pending", nullable=False, index=True)
    reviewer_id = Column(String, ForeignKey("employees.id"), nullable=True)
    review_comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    reviewed_at = Column(DateTime, nullable=True)


class GoalAcceptance(Base):
    """Trilha de auditoria: cada aceite guarda como a meta estava naquele momento."""

    __tablename__ = "goal_acceptances"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    goal_id = Column(
        String, ForeignKey("goals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    employee_id = Column(String, ForeignKey("employees.id"), nullable=False)
    title = Column(String(150), nullable=False)
    target_value = Column(Float, nullable=False)
    unit = Column(String(50), nullable=True)
    start_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    accepted_at = Column(DateTime, default=datetime.utcnow, nullable=False)

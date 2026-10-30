import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from app.shared.db import Base


class PotentialAssessment(Base):
    """Questionário de potencial preenchido pela liderança (Eixo Y do 9-Box)."""

    __tablename__ = "potential_assessments"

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
    evaluator_id = Column(String, ForeignKey("employees.id"), nullable=False)
    learning_agility = Column(Integer, nullable=False)
    leadership = Column(Integer, nullable=False)
    ambition = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

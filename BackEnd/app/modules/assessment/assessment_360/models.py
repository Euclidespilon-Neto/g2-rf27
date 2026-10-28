from datetime import datetime
import uuid

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    String,
    UniqueConstraint,
    JSON,
)

from app.shared.db import Base


class EvaluationAnswer(Base):
    """
    Resposta de um participante a uma pergunta
    de uma Avaliação 360°.
    """

    __tablename__ = "evaluation_360_answers"

    __table_args__ = (
        UniqueConstraint(
            "assessment_id",
            "question_id",
            "evaluator_id",
            name="uq_evaluation_360_answer",
        ),
    )

    id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    assessment_id = Column(
        String,
        nullable=False,
        index=True,
    )

    question_id = Column(
        String,
        nullable=False,
        index=True,
    )

    evaluator_id = Column(
        String,
        nullable=False,
        index=True,
    )

    score_value = Column(
        Integer,
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )


class EvaluationSubmission(Base):
    """Registro do envio de uma avaliação por participante."""

    __tablename__ = "evaluation_360_submissions"

    assessment_id = Column(String, primary_key=True)
    evaluator_id = Column(String, primary_key=True)
    submitted_at = Column(DateTime, default=datetime.utcnow, nullable=False)

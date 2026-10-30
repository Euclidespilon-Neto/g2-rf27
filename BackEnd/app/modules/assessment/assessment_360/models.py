from datetime import datetime
import uuid

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    JSON,
)

from app.shared.db import Base


class Assessment360(Base):
    """Ciclo de Avaliação 360° de um colaborador."""

    __tablename__ = "evaluation_360_assessments"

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

    status = Column(String(20), default="planning", nullable=False)
    pdca = Column(JSON, nullable=False)
    feedback_weights = Column(JSON, nullable=False)
    participants = Column(JSON, nullable=False)
    feedbacks = Column(JSON, default=list, nullable=False)
    score = Column(Float, nullable=True)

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

    feedback_type = Column(
        String(20),
        nullable=True,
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

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class FeedbackType(str, Enum):
    SELF = "self"
    MANAGER = "manager"
    PEER = "peer"
    SUBORDINATE = "subordinate"


class EvaluationStatus(str, Enum):
    PLANNING = "planning"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class PDCAStage(str, Enum):
    PLAN = "plan"
    DO = "do"
    CHECK = "check"
    ACT = "act"


class CompetencyEvaluation(BaseModel):
    competency: str = Field(
        ...,
        example="Comunicação",
    )

    question: str = Field(
        ...,
        example="Comunica informações de forma clara?",
    )

    score: int = Field(
        ...,
        ge=1,
        le=5,
        example=4,
    )

    comment: str | None = Field(
        None,
        example="Demonstra boa comunicação com a equipe.",
    )


class Feedback360(BaseModel):
    evaluator_id: str = Field(
        ...,
        example="employee-123",
    )

    feedback_type: FeedbackType = Field(
        ...,
        example=FeedbackType.PEER,
    )

    competencies: list[CompetencyEvaluation] = Field(
        default_factory=list,
    )


class FeedbackWeights(BaseModel):
    manager: float = Field(
        0.50,
        ge=0,
        le=1,
    )

    peers: float = Field(
        0.30,
        ge=0,
        le=1,
    )

    self_evaluation: float = Field(
        0.20,
        ge=0,
        le=1,
    )

    subordinate: float = Field(
        0.0,
        ge=0,
        le=1,
    )


class DevelopmentAction(BaseModel):
    competency: str = Field(
        ...,
        example="Liderança",
    )

    action: str = Field(
        ...,
        example="Realizar treinamento de liderança",
    )

    deadline: datetime | None = None

    completed: bool = False


class PDCAPlan(BaseModel):
    current_stage: PDCAStage = PDCAStage.PLAN

    objectives: list[str] = Field(
        default_factory=list,
    )

    development_actions: list[DevelopmentAction] = Field(
        default_factory=list,
    )


class Evaluation360Create(BaseModel):
    employee_id: str = Field(
        ...,
        example="employee-123",
    )

    objectives: list[str] = Field(
        default_factory=list,
        example=[
            "Melhorar comunicação",
            "Desenvolver liderança",
        ],
    )


class Evaluation360Response(BaseModel):
    id: str

    employee_id: str

    status: EvaluationStatus

    pdca: PDCAPlan

    feedback_weights: FeedbackWeights

    feedbacks: list[Feedback360] = Field(
        default_factory=list,
    )

    score: float | None = Field(
        None,
        ge=0,
        le=100,
    )

    created_at: datetime

    updated_at: datetime | None = None


class EvaluationSubmissionResponse(BaseModel):
    assessment_id: str
    status: Literal["completed"]
    submitted_at: datetime
    message: str


class EvaluationSubmissionStatusResponse(BaseModel):
    assessment_id: str
    status: Literal["pending", "completed"]
    submitted_at: datetime | None = None


class AnonymousPerspectiveResult(BaseModel):
    perspective: FeedbackType
    responses_count: int
    average_score: float


class EvaluationAnswerCreate(BaseModel):
    score_value: int = Field(
        ...,
        ge=1,
        le=5,
        example=4,
    )


class EvaluationAnswerResponse(BaseModel):
    id: str
    assessment_id: str
    question_id: str
    evaluator_id: str
    score_value: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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

    deadline: date | None = None

    completed: bool = False


class PDCAPlan(BaseModel):
    current_stage: PDCAStage = PDCAStage.PLAN

    objectives: list[str] = Field(
        default_factory=list,
    )

    development_actions: list[DevelopmentAction] = Field(
        default_factory=list,
    )


class DevelopmentActionInput(BaseModel):
    competency: str = Field(..., min_length=1, max_length=80)
    action: str = Field(..., min_length=1, max_length=300)
    deadline: date | None = None
    completed: bool = False

    @field_validator("competency", "action")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Preencha a competência e a ação.")
        return value


class PDCAUpdate(BaseModel):
    current_stage: PDCAStage
    objectives: list[str] = Field(default_factory=list, max_length=10)
    development_actions: list[DevelopmentActionInput] = Field(default_factory=list, max_length=20)

    @field_validator("objectives")
    @classmethod
    def clean_objectives(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value]
        if any(not item or len(item) > 200 for item in cleaned):
            raise ValueError("Cada objetivo precisa ter de 1 a 200 caracteres.")
        return cleaned


class Participant360(BaseModel):
    evaluator_id: str = Field(
        ...,
        min_length=1,
        example="employee-456",
    )

    feedback_type: FeedbackType = Field(
        ...,
        example=FeedbackType.MANAGER,
    )


class Evaluation360Create(BaseModel):
    employee_id: str = Field(
        ...,
        example="employee-123",
    )

    participants: list[Participant360] = Field(
        ...,
        min_length=1,
    )

    objectives: list[str] = Field(
        default_factory=list,
        example=[
            "Melhorar comunicação",
            "Desenvolver liderança",
        ],
    )

    @model_validator(mode="after")
    def validate_participants(self):
        evaluators = [item.evaluator_id for item in self.participants]
        if len(set(evaluators)) != len(evaluators):
            raise ValueError("Cada participante pode aparecer apenas uma vez.")

        for participant in self.participants:
            is_self_type = participant.feedback_type == FeedbackType.SELF
            is_employee = participant.evaluator_id == self.employee_id
            if is_self_type != is_employee:
                raise ValueError(
                    "A autoavaliação é feita somente pelo próprio colaborador."
                )
        return self


class Evaluation360Response(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str

    employee_id: str

    status: EvaluationStatus

    pdca: PDCAPlan

    feedback_weights: FeedbackWeights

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
    average_score: float | None


class Assessment360ResultsResponse(BaseModel):
    assessment_id: str
    status: EvaluationStatus
    score: float | None
    perspectives: list[AnonymousPerspectiveResult]


class PendingAssessmentResponse(BaseModel):
    assessment_id: str
    employee_id: str
    employee_name: str
    feedback_type: FeedbackType
    status: EvaluationStatus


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
    feedback_type: FeedbackType | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

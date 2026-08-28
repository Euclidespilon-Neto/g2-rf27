from pydantic import BaseModel, EmailStr, Field
from datetime import datetime, date
from typing import Optional, List
from enum import Enum

class EmployeeBase(BaseModel):
    full_name: str = Field(..., example="João da Silva")
    email: EmailStr = Field(..., example="joao@empresa.com")
    cpf: str = Field(..., min_length=11, max_length=14, example="123.456.789-00")
    phone: Optional[str] = Field(None, example="(11) 99999-9999")
    department: Optional[str] = Field(None, example="Tecnologia")
    position: Optional[str] = Field(None, example="Desenvolvedor Backend")
    birth_date: Optional[date] = Field(None, example="1995-05-20")

class EmployeeCreate(EmployeeBase):
    password: str = Field(..., min_length=6, example="SenhaSegura123")
    role: str = Field("employee", example="employee")

class EmployeeResponse(EmployeeBase):
    id: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class EvaluationStatus(str, Enum):
    PLANNING = "planning"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class FeedbackType(str, Enum):
    SELF = "self"
    MANAGER = "manager"
    PEER = "peer"
    SUBORDINATE = "subordinate"


class PDCAStage(str, Enum):
    PLAN = "plan"
    DO = "do"
    CHECK = "check"
    ACT = "act"


class CompetencyEvaluation(BaseModel):
    competency: str = Field(..., example="Comunicação")
    score: float = Field(..., ge=1, le=5, example=4)
    comment: Optional[str] = Field(
        None,
        example="Demonstra boa comunicação com a equipe."
    )


class Feedback360(BaseModel):
    evaluator_id: str = Field(..., example="employee-123")
    feedback_type: FeedbackType = Field(
        ...,
        example=FeedbackType.PEER
    )
    competencies: List[CompetencyEvaluation] = Field(
        default_factory=list
    )


class DevelopmentAction(BaseModel):
    competency: str = Field(..., example="Liderança")
    action: str = Field(
        ...,
        example="Participar de treinamento de liderança"
    )
    deadline: Optional[date] = Field(
        None,
        example="2026-12-30"
    )
    completed: bool = False


class Evaluation360Create(BaseModel):
    employee_id: str = Field(..., example="employee-123")
    goals: List[str] = Field(
        default_factory=list,
        example=["Melhorar comunicação", "Desenvolver liderança"]
    )


class Evaluation360Response(BaseModel):
    id: str
    employee_id: str
    status: EvaluationStatus
    current_stage: PDCAStage
    goals: List[str] = Field(default_factory=list)
    feedbacks: List[Feedback360] = Field(default_factory=list)
    development_actions: List[DevelopmentAction] = Field(
        default_factory=list
    )
    created_at: datetime
    updated_at: Optional[datetime] = None        
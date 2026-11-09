
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class GoalCreate(BaseModel):
    employee_id: str = Field(min_length=1)
    title: str = Field(min_length=3, max_length=150)
    description: str | None = None
    target_value: float = Field(gt=0)
    current_value: float = Field(default=0, ge=0)
    unit: str | None = Field(default=None, max_length=50)
    start_date: date | None = None
    due_date: date | None = None
    status: Literal["active", "completed", "cancelled"] = "active"

    @model_validator(mode="after")
    def validate_dates(self):
        if (
            self.start_date
            and self.due_date
            and self.due_date < self.start_date
        ):
            raise ValueError(
                "O prazo final não pode ser anterior à data inicial."
            )
        return self


class GoalUpdate(BaseModel):
    """Campos que o RH ou o gestor podem corrigir. O valor atual fica de fora:
    ele só muda pelo progresso aprovado."""

    title: str | None = Field(default=None, min_length=3, max_length=150)
    description: str | None = None
    target_value: float | None = Field(default=None, gt=0)
    unit: str | None = Field(default=None, max_length=50)
    start_date: date | None = None
    due_date: date | None = None
    # "completed" é calculado pelo valor; aqui só se cancela ou reativa.
    status: Literal["active", "cancelled"] | None = None


class GoalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    employee_id: str
    title: str
    description: str | None
    target_value: float
    current_value: float
    unit: str | None
    start_date: date | None
    due_date: date | None
    status: str
    created_at: datetime
    accepted_at: datetime | None = None


class ProgressRequestCreate(BaseModel):
    requested_value: float = Field(ge=0)
    note: str | None = Field(default=None, max_length=500)


class ProgressApprove(BaseModel):
    comment: str | None = Field(default=None, max_length=500)


class ProgressReject(BaseModel):
    comment: str = Field(min_length=3, max_length=500)


class ProgressRequestResponse(BaseModel):
    id: str
    goal_id: str
    goal_title: str
    employee_id: str
    employee_name: str
    previous_value: float
    requested_value: float
    target_value: float
    unit: str | None
    note: str | None
    status: Literal["pending", "approved", "rejected"]
    reviewer_name: str | None
    review_comment: str | None
    created_at: datetime
    reviewed_at: datetime | None


class GoalWithProgressResponse(GoalResponse):
    # Último pedido de progresso: aguardando, aprovado ou recusado.
    latest_request: ProgressRequestResponse | None = None


class GoalAcceptanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    goal_id: str
    employee_id: str
    title: str
    target_value: float
    unit: str | None
    start_date: date | None
    due_date: date | None
    accepted_at: datetime

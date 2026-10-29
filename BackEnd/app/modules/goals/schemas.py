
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

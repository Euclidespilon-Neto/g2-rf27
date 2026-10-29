from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


OccurrenceType = Literal["absence", "lateness", "other"]


class AttendanceOccurrenceCreate(BaseModel):
    employee_id: str = Field(min_length=1)
    occurrence_date: date
    occurrence_type: OccurrenceType
    duration_hours: float = Field(gt=0, le=24)
    is_justified: bool = False
    notes: str | None = Field(default=None, max_length=2000)


class AttendanceOccurrenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    employee_id: str
    occurrence_date: date
    occurrence_type: OccurrenceType
    duration_hours: float
    is_justified: bool
    notes: str | None
    created_at: datetime
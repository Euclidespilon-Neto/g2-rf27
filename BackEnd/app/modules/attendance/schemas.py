from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


OccurrenceType = Literal["absence", "lateness", "other"]


class AttendanceOccurrenceUpdate(BaseModel):
    occurrence_date: date
    occurrence_type: OccurrenceType
    duration_hours: float = Field(gt=0, le=24)
    is_justified: bool = False
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("occurrence_date")
    @classmethod
    def not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("A data da ocorrência não pode ser no futuro.")
        return value


class AttendanceOccurrenceCreate(AttendanceOccurrenceUpdate):
    employee_id: str = Field(min_length=1)


class AttendanceOccurrenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    employee_id: str
    employee_name: str | None = None
    occurrence_date: date
    occurrence_type: OccurrenceType
    duration_hours: float
    is_justified: bool
    notes: str | None
    registered_by_name: str | None = None
    created_at: datetime


class AttendanceSummaryRow(BaseModel):
    employee_id: str
    employee_name: str
    area_name: str | None
    # Sem carga horária cadastrada, não há como calcular o absenteísmo.
    planned_hours: float | None
    absence_hours: float
    justified_absence_hours: float
    unjustified_absence_hours: float
    lateness_hours: float
    absenteeism_percentage: float | None
    occurrences_count: int

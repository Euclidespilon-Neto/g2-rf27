from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PotentialCreate(BaseModel):
    learning_agility: int = Field(ge=1, le=5)
    leadership: int = Field(ge=1, le=5)
    ambition: int = Field(ge=1, le=5)


class PotentialResponse(PotentialCreate):
    model_config = ConfigDict(from_attributes=True)

    id: str
    employee_id: str
    evaluator_id: str
    created_at: datetime


class NineBoxResponse(BaseModel):
    employee_id: str
    okr_score: float | None
    behavioral_score: float | None
    absence_penalty: float
    performance_x: float | None
    potential_y: float | None
    quadrant: str | None
    missing: list[str]
    # Meses de casa pela data de admissão, quando informada.
    tenure_months: int | None = None
    # Estrela com menos de 6 meses de casa: vai para a Banca de Calibração.
    incongruent: bool = False

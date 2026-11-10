from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

# Rascunho, aguardando o gestor, aguardando o gerente, publicado ou devolvido.
ProcedureStatus = Literal["draft", "pending_supervisor", "pending_manager", "published", "rejected"]


def required(value):
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValueError("Campo obrigatório.")
    return value


def clean_title(value: Optional[str]) -> Optional[str]:
    return value.strip() if value is not None else value


def blank_to_none(value: Optional[str]) -> Optional[str]:
    if value is None:
        return value
    return value.strip() or None


class ProcedureCreate(BaseModel):
    title: str = Field(max_length=180)
    summary: Optional[str] = Field(default=None, max_length=300)
    # Só categorias cadastradas pelo RH; não há texto livre.
    category_id: Optional[str] = None
    area_id: Optional[str] = None
    content: str

    _required = field_validator("title", "content")(required)
    _title = field_validator("title")(clean_title)
    _optional = field_validator("summary", "category_id", "area_id")(blank_to_none)


class ProcedureUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=180)
    summary: Optional[str] = Field(default=None, max_length=300)
    category_id: Optional[str] = None
    area_id: Optional[str] = None
    content: Optional[str] = None

    _required = field_validator("title", "content")(required)
    _title = field_validator("title")(clean_title)
    _optional = field_validator("summary", "category_id", "area_id")(blank_to_none)


class ProcedureReviewItem(BaseModel):
    action: Literal["submitted", "approved", "rejected"]
    stage: str
    reviewer_name: Optional[str]
    comment: Optional[str]
    created_at: datetime


class ProcedureDecision(BaseModel):
    comment: Optional[str] = Field(default=None, max_length=500)


class ProcedureRejection(BaseModel):
    comment: str = Field(min_length=3, max_length=500)


class ProcedureResponse(BaseModel):
    id: str
    title: str
    summary: Optional[str]
    # Nome da categoria cadastrada.
    category: Optional[str]
    category_id: Optional[str] = None
    area_id: Optional[str]
    area_name: Optional[str]
    status: ProcedureStatus
    content: str
    version: int
    created_by_id: Optional[str]
    created_by_name: Optional[str] = None
    updated_by_id: Optional[str]
    updated_by_name: Optional[str]
    created_at: datetime
    updated_at: datetime
    # Quem precisa aprovar agora, quando está aguardando.
    current_reviewer_name: Optional[str] = None
    # Motivo da última devolução, quando está devolvido.
    rejection_reason: Optional[str] = None
    reviews: list[ProcedureReviewItem] = []

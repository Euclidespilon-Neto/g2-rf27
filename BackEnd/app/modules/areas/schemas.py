from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


def clean_name(value: Optional[str]) -> Optional[str]:
    if value is None:
        return value
    value = value.strip()
    if len(value) < 2:
        raise ValueError("Informe um nome com pelo menos 2 caracteres.")
    return value


class AreaCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)

    _name = field_validator("name")(clean_name)


class AreaUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)

    _name = field_validator("name")(clean_name)


class AreaMember(BaseModel):
    id: str
    full_name: str
    email: str


class AreaResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    members: list[AreaMember]
    created_at: datetime
    updated_at: datetime

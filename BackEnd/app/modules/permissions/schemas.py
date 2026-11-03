from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.permissions.catalog import PERMISSIONS


def validate_permission_keys(keys: list[str]) -> list[str]:
    unknown = sorted(set(keys) - set(PERMISSIONS))
    if unknown:
        raise ValueError(f"Permissões inexistentes: {', '.join(unknown)}.")
    return sorted(set(keys))


class PermissionAction(BaseModel):
    key: str
    action: str
    description: str


class PermissionModuleInfo(BaseModel):
    key: str
    name: str
    actions: list[PermissionAction]


class GroupCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)
    permissions: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Informe um nome com pelo menos 2 caracteres.")
        return value

    @field_validator("permissions")
    @classmethod
    def check_permissions(cls, value: list[str]) -> list[str]:
        return validate_permission_keys(value)


class GroupUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Informe um nome com pelo menos 2 caracteres.")
        return value


class GroupMember(BaseModel):
    id: str
    full_name: str
    email: str


class GroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str]
    permissions: list[str]
    members: list[GroupMember]
    created_at: datetime
    updated_at: datetime


class GroupPermissionsUpdate(BaseModel):
    permissions: list[str]

    @field_validator("permissions")
    @classmethod
    def check_permissions(cls, value: list[str]) -> list[str]:
        return validate_permission_keys(value)

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class EmployeeBase(BaseModel):
    full_name: str = Field(..., example="João da Silva")
    email: EmailStr = Field(..., example="joao@empresa.com")
    cpf: str = Field(
        ...,
        min_length=11,
        max_length=14,
        example="123.456.789-00",
    )
    phone: Optional[str] = Field(
        None,
        example="(11) 99999-9999",
    )
    department: Optional[str] = Field(
        None,
        example="Tecnologia",
    )
    position: Optional[str] = Field(
        None,
        example="Desenvolvedor Backend",
    )
    birth_date: Optional[date] = Field(
        None,
        example="1995-05-20",
    )


class EmployeeCreate(EmployeeBase):
    password: str = Field(
        ...,
        min_length=6,
        example="SenhaSegura123",
    )
    role: str = Field(
        "employee",
        example="employee",
    )


class EmployeeResponse(EmployeeBase):
    id: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
<<<<<<< HEAD
        from_attributes = True
=======
        from_attributes = True
>>>>>>> 9cef947 (feat(iniciando configuração do db e outros ajustes))

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


def check_admission_date(value: Optional[date]) -> Optional[date]:
    if value is not None and value > date.today():
        raise ValueError("A data de admissão não pode estar no futuro.")
    return value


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
    monthly_working_hours: Optional[float] = Field(
    None,
    gt=0,
    le=744,
    description="Carga horária contratual mensal em horas.",
)
    admission_date: Optional[date] = Field(None, description="Data de admissão.")
    area_id: Optional[str] = Field(None, description="Área da empresa.")
    manager_id: Optional[str] = Field(None, description="Supervisor direto.")

    @field_validator("admission_date")
    @classmethod
    def admission_not_in_future(cls, value: Optional[date]) -> Optional[date]:
        return check_admission_date(value)


class EmployeeCreate(EmployeeBase):
    password: str = Field(..., min_length=6, example="SenhaSegura123")

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, password: str) -> str:
        if len(password.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no máximo 72 bytes em UTF-8.")
        return password


class EmployeeSummary(BaseModel):
    """Usado nas listas: sem CPF, para não expor dado pessoal (LGPD)."""

    id: str
    full_name: str
    email: str
    phone: Optional[str] = None
    department: Optional[str] = None
    position: Optional[str] = None
    birth_date: Optional[date] = None
    admission_date: Optional[date] = None
    monthly_working_hours: Optional[float] = None
    area_id: Optional[str] = None
    area_name: Optional[str] = None
    manager_id: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class EmployeeResponse(EmployeeSummary):
    cpf: str


class EmployeeDetail(EmployeeSummary):
    # Só vem preenchido para a própria pessoa ou quem pode alterar colaboradores.
    cpf: Optional[str] = None


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    cpf: Optional[str] = Field(None, min_length=11, max_length=14)
    phone: Optional[str] = Field(None, max_length=30)
    position: Optional[str] = Field(None, max_length=100)
    birth_date: Optional[date] = None
    admission_date: Optional[date] = None
    monthly_working_hours: Optional[float] = Field(None, gt=0, le=744)

    @field_validator("admission_date")
    @classmethod
    def admission_not_in_future(cls, value: Optional[date]) -> Optional[date]:
        return check_admission_date(value)


class OrgChartNode(BaseModel):
    """Só o necessário para desenhar o organograma, sem dados pessoais."""

    id: str
    full_name: str
    email: str
    position: Optional[str] = None
    area_id: Optional[str] = None
    area_name: Optional[str] = None
    manager_id: Optional[str] = None

    class Config:
        from_attributes = True


class OrganizationUpdate(BaseModel):
    area_id: Optional[str] = None
    manager_id: Optional[str] = None

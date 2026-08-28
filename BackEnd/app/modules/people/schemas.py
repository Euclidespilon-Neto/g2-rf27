from pydantic import BaseModel, EmailStr
from datetime import datetime

# Dados recebidos ao cadastrar um colaborador
class EmployeeCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str = "employee"

# Dados retornados pela API (sem expor a senha)
class EmployeeResponse(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
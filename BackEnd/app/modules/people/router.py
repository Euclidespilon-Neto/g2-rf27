from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from datetime import datetime
import uuid

from app.modules.people.schemas import EmployeeCreate, EmployeeResponse
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/people", tags=["Pessoas / Colaboradores"])

# Banco de dados temporário em memória para testar
fake_employees_db = []

@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    payload: EmployeeCreate,
    current_user: dict = Depends(get_current_user)  # Rota protegida por JWT
):
    # Verifica se e-mail já existe no mock
    if any(emp["email"] == payload.email for emp in fake_employees_db):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="E-mail já cadastrado na plataforma."
        )

    new_employee = {
        "id": str(uuid.uuid4()),
        "full_name": payload.full_name,
        "email": payload.email,
        "role": payload.role,
        "is_active": True,
        "created_at": datetime.now()
    }
    
    fake_employees_db.append(new_employee)
    return new_employee

@router.get("/", response_model=List[EmployeeResponse])
async def list_employees(
    current_user: dict = Depends(get_current_user)  # Rota protegida por JWT
):
    return fake_employees_db
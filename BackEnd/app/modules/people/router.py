from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.modules.people.models import Employee
from app.modules.people.schemas import EmployeeCreate, EmployeeResponse
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/people", tags=["Pessoas / Colaboradores"])


@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if db.query(Employee).filter(Employee.email == payload.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe um colaborador cadastrado com este e-mail."
        )
    if db.query(Employee).filter(Employee.cpf == payload.cpf).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe um colaborador cadastrado com este CPF."
        )

    employee = Employee(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        cpf=payload.cpf,
        phone=payload.phone,
        department=payload.department,
        position=payload.position,
        birth_date=payload.birth_date,
        role="employee",
        is_active=True,
    )
    db.add(employee)
    try:
        db.commit()
        db.refresh(employee)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe um colaborador com este e-mail ou CPF.",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível salvar o colaborador.",
        ) from exc
    return employee

@router.get("/", response_model=list[EmployeeResponse])
async def list_employees(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return db.query(Employee).order_by(Employee.created_at.desc()).all()
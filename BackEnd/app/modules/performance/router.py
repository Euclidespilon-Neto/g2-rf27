
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.people.models import Employee
from app.modules.performance.models import PotentialAssessment
from app.modules.performance.schemas import (
    NineBoxResponse,
    PotentialCreate,
    PotentialResponse,
)
from app.modules.performance.service import calculate_nine_box, calculate_p2
from app.shared.db import get_db
from app.shared.dependencies import HR_ROLES, get_current_user, get_hr_user

router = APIRouter(prefix="/performance", tags=["Desempenho"])

LEADERSHIP_ROLES = HR_ROLES | {"manager"}


def get_employee_or_404(db: Session, employee_id: str) -> Employee:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Colaborador não encontrado.",
        )
    return employee


@router.get("/p2/{employee_id}")
def get_employee_p2(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Colaborador não encontrado.",
        )

    role = str(current_user.get("role", "")).lower()

    # Colaboradores só podem consultar o próprio P2.
    # RH e administradores podem consultar outros colaboradores.
    if (
        current_user["user_id"] != employee_id
        and role not in {"admin", "hr", "rh"}
    ):
        raise HTTPException(
            status_code=403,
            detail="Você não tem permissão para consultar o P2 deste colaborador.",
        )

    return calculate_p2(db, employee_id)


@router.post(
    "/potential/{employee_id}",
    response_model=PotentialResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_potential_assessment(
    employee_id: str,
    payload: PotentialCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Registra o questionário de potencial preenchido pela liderança."""

    role = str(current_user.get("role", "")).lower()
    if role not in LEADERSHIP_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Somente a liderança pode avaliar o potencial.",
        )
    if current_user["user_id"] == employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ninguém pode avaliar o próprio potencial.",
        )

    get_employee_or_404(db, employee_id)
    assessment = PotentialAssessment(
        **payload.model_dump(),
        employee_id=employee_id,
        evaluator_id=current_user["user_id"],
    )
    db.add(assessment)

    try:
        db.commit()
        db.refresh(assessment)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível salvar a avaliação de potencial.",
        ) from exc

    return assessment


@router.get("/nine-box", response_model=list[NineBoxResponse])
def list_nine_box(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_hr_user),
):
    """Retorna a posição no 9-Box de todos os colaboradores ativos."""

    employees = (
        db.query(Employee)
        .filter(Employee.is_active.is_(True))
        .order_by(Employee.full_name)
        .all()
    )
    return [calculate_nine_box(db, employee.id) for employee in employees]


@router.get("/nine-box/{employee_id}", response_model=NineBoxResponse)
def get_employee_nine_box(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    get_employee_or_404(db, employee_id)

    role = str(current_user.get("role", "")).lower()
    if current_user["user_id"] != employee_id and role not in HR_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para consultar este 9-Box.",
        )

    return calculate_nine_box(db, employee_id)


from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.people.models import Employee
from app.modules.people.organization import team_ids
from app.modules.performance.models import PotentialAssessment
from app.modules.performance.schemas import (
    NineBoxResponse,
    PotentialCreate,
    PotentialResponse,
)
from app.modules.performance.service import calculate_nine_box, calculate_p2
from app.modules.permissions.dependencies import require_permission
from app.modules.permissions.service import has_permission
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/performance", tags=["Desempenho"])

# Quem tem esta permissão vê o 9-Box da empresa inteira (CEO, RH). Os demais
# veem só o próprio e o de quem está abaixo deles no organograma.
NINE_BOX_ALL = "nine_box.view"


def nine_box_scope(db: Session, user: dict) -> set[str] | None:
    """None: vê todos. Senão, os ids que a pessoa pode ver."""
    if has_permission(db, user, NINE_BOX_ALL):
        return None
    return {user["user_id"], *team_ids(db, user["user_id"])}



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

    # Sem goals.view, cada pessoa consulta só o próprio P2.
    if (
        current_user["user_id"] != employee_id
        and not has_permission(db, current_user, "goals.view")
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
    current_user: dict = Depends(require_permission("potential.create")),
):
    """Registra o questionário de potencial preenchido pela liderança."""

    if current_user["user_id"] == employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ninguém pode avaliar o próprio potencial.",
        )

    get_employee_or_404(db, employee_id)
    scope = nine_box_scope(db, current_user)
    if scope is not None and employee_id not in scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você só pode avaliar o potencial da sua equipe.",
        )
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
    current_user: dict = Depends(get_current_user),
):
    """9-Box de quem a pessoa pode ver: todos, ou ela e a equipe abaixo dela."""

    query = db.query(Employee).filter(Employee.is_active.is_(True))
    scope = nine_box_scope(db, current_user)
    if scope is not None:
        query = query.filter(Employee.id.in_(scope))
    employees = query.order_by(Employee.full_name).all()
    return [calculate_nine_box(db, employee.id) for employee in employees]


@router.get("/nine-box/{employee_id}", response_model=NineBoxResponse)
def get_employee_nine_box(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    get_employee_or_404(db, employee_id)

    scope = nine_box_scope(db, current_user)
    if scope is not None and employee_id not in scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para consultar este 9-Box.",
        )

    return calculate_nine_box(db, employee_id)

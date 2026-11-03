
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.goals.models import Goal
from app.modules.goals.schemas import GoalCreate, GoalResponse
from app.modules.people.models import Employee
from app.modules.permissions.dependencies import require_permission
from app.modules.permissions.service import has_permission
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/goals", tags=["Metas e OKRs"])


@router.post(
    "/",
    response_model=GoalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_goal(
    payload: GoalCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("goals.create")),
):
    employee = (
        db.query(Employee)
        .filter(Employee.id == payload.employee_id)
        .first()
    )

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Colaborador não encontrado.",
        )

    goal = Goal(**payload.model_dump())
    db.add(goal)

    try:
        db.commit()
        db.refresh(goal)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível salvar a meta.",
        ) from exc

    return goal


@router.get("/", response_model=list[GoalResponse])
def list_goals(
    employee_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = db.query(Goal)

    # Sem goals.view, cada pessoa vê só as próprias metas.
    if not has_permission(db, current_user, "goals.view"):
        query = query.filter(Goal.employee_id == current_user["user_id"])

    if employee_id:
        query = query.filter(Goal.employee_id == employee_id)

    return query.order_by(Goal.created_at.desc()).all()

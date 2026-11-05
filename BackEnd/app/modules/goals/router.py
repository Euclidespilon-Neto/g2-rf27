
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.goals import progress
from app.modules.goals.models import Goal
from app.modules.goals.schemas import (
    GoalCreate,
    GoalResponse,
    GoalWithProgressResponse,
    ProgressApprove,
    ProgressReject,
    ProgressRequestCreate,
    ProgressRequestResponse,
)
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


@router.get("/", response_model=list[GoalWithProgressResponse])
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

    return [
        progress.goal_response(db, goal)
        for goal in query.order_by(Goal.created_at.desc()).all()
    ]


@router.post(
    "/{goal_id}/progress-requests",
    response_model=ProgressRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def request_progress(
    goal_id: str,
    payload: ProgressRequestCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """O dono da meta informa o progresso; o valor só muda depois da aprovação."""
    request = progress.create_request(
        db, current_user, goal_id, payload.requested_value, payload.note
    )
    return progress.request_response(db, request)



@router.post("/progress-requests/{request_id}/approve", response_model=ProgressRequestResponse)
def approve_progress(
    request_id: str,
    payload: ProgressApprove,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Aplica o valor na meta. Se atingir o alvo, a meta fica concluída."""
    request = progress.review(db, current_user, request_id, True, payload.comment)
    return progress.request_response(db, request)


@router.post("/progress-requests/{request_id}/reject", response_model=ProgressRequestResponse)
def reject_progress(
    request_id: str,
    payload: ProgressReject,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Recusa com motivo; o valor da meta não muda."""
    request = progress.review(db, current_user, request_id, False, payload.comment)
    return progress.request_response(db, request)

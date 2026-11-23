
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.audit import record_audit, snapshot
from app.modules.goals import progress
from app.modules.goals.models import Goal
from app.modules.goals.schemas import (
    GoalAcceptanceResponse,
    GoalCreate,
    GoalResponse,
    GoalUpdate,
    GoalWithProgressResponse,
    ProgressApprove,
    ProgressReject,
    ProgressRequestCreate,
    ProgressRequestResponse,
)
from app.modules.people.models import Employee
from app.modules.permissions.dependencies import require_permission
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
        db.flush()
        record_audit(
            db, "goal.created", "goal", goal.id, None, snapshot(goal),
        )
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

    # Sem goals.view, cada pessoa vê as próprias metas e as da equipe
    # abaixo dela no organograma.
    owners = progress.visible_owner_ids(db, current_user)
    if owners is not None:
        query = query.filter(Goal.employee_id.in_(owners))

    if employee_id:
        query = query.filter(Goal.employee_id == employee_id)

    return [
        progress.goal_response(db, goal)
        for goal in query.order_by(Goal.created_at.desc()).all()
    ]


@router.get("/progress-requests", response_model=list[ProgressRequestResponse])
def list_reviewable_requests(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Pedidos aguardando que a pessoa pode aprovar."""
    return [
        progress.request_response(db, request)
        for request in progress.reviewable_requests(db, current_user)
    ]


@router.get("/{goal_id}/progress-requests", response_model=list[ProgressRequestResponse])
def goal_progress_history(
    goal_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return [
        progress.request_response(db, request)
        for request in progress.history(db, current_user, goal_id)
    ]


@router.post("/{goal_id}/accept", response_model=GoalWithProgressResponse)
def accept_goal(
    goal_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Aceite digital: a meta só passa a valer depois que o dono aceita."""
    return progress.goal_response(db, progress.accept_goal(db, current_user, goal_id))


@router.get("/{goal_id}/acceptances", response_model=list[GoalAcceptanceResponse])
def goal_acceptances(
    goal_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Trilha de auditoria dos aceites da meta."""
    return progress.acceptances(db, current_user, goal_id)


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



@router.patch("/{goal_id}", response_model=GoalWithProgressResponse)
def update_goal(
    goal_id: str,
    payload: GoalUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_permission("goals.update")),
):
    """Corrige a meta. O valor atual só muda pelo progresso aprovado."""
    goal = progress.update_goal(db, goal_id, payload.model_dump(exclude_unset=True))
    return progress.goal_response(db, goal)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(
    goal_id: str,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_permission("goals.delete")),
):
    """Apaga a meta e o histórico de progresso dela."""
    progress.delete_goal(db, goal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

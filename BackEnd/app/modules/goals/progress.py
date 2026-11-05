from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.goals.models import Goal, GoalProgressRequest
from app.modules.goals.schemas import GoalWithProgressResponse, ProgressRequestResponse
from app.modules.people.models import Employee


def name_of(db: Session, employee_id: str | None) -> str | None:
    employee = db.get(Employee, employee_id) if employee_id else None
    return employee.full_name if employee else None


def request_response(db: Session, request: GoalProgressRequest) -> ProgressRequestResponse:
    goal = db.get(Goal, request.goal_id)
    return ProgressRequestResponse(
        id=request.id,
        goal_id=goal.id,
        goal_title=goal.title,
        employee_id=goal.employee_id,
        employee_name=name_of(db, goal.employee_id) or "Colaborador",
        previous_value=request.previous_value,
        requested_value=request.requested_value,
        target_value=goal.target_value,
        unit=goal.unit,
        note=request.note,
        status=request.status,
        reviewer_name=name_of(db, request.reviewer_id),
        review_comment=request.review_comment,
        created_at=request.created_at,
        reviewed_at=request.reviewed_at,
    )


def latest_request(db: Session, goal_id: str) -> GoalProgressRequest | None:
    return (
        db.query(GoalProgressRequest)
        .filter(GoalProgressRequest.goal_id == goal_id)
        .order_by(GoalProgressRequest.created_at.desc())
        .first()
    )


def goal_response(db: Session, goal: Goal) -> GoalWithProgressResponse:
    latest = latest_request(db, goal.id)
    return GoalWithProgressResponse.model_validate(goal).model_copy(
        update={"latest_request": request_response(db, latest) if latest else None}
    )


def get_goal_or_404(db: Session, goal_id: str) -> Goal:
    goal = db.get(Goal, goal_id)
    if goal is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Meta não encontrada.")
    return goal


def create_request(
    db: Session, user: dict, goal_id: str, requested_value: float, note: str | None
) -> GoalProgressRequest:
    goal = get_goal_or_404(db, goal_id)
    if goal.employee_id != user["user_id"]:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Só o dono da meta pode informar o progresso."
        )
    if goal.status != "active":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Só metas em andamento recebem progresso."
        )
    pending = latest_request(db, goal_id)
    if pending is not None and pending.status == "pending":
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Esta meta já tem um progresso aguardando a aprovação do gestor.",
        )
    request = GoalProgressRequest(
        goal_id=goal_id,
        requested_by_id=user["user_id"],
        previous_value=goal.current_value,
        requested_value=requested_value,
        note=(note or "").strip() or None,
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return request

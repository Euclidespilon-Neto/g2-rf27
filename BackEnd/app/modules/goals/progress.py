from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.audit import record_audit, snapshot
from app.modules.goals.models import Goal, GoalAcceptance, GoalProgressRequest
from app.modules.goals.schemas import GoalWithProgressResponse, ProgressRequestResponse
from app.modules.people.models import Employee
from app.modules.people.organization import team_ids
from app.modules.permissions.service import has_permission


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


def visible_owner_ids(db: Session, user: dict) -> set[str] | None:
    """None: vê as metas de todos. Senão, as próprias e as da equipe."""
    if has_permission(db, user, "goals.view"):
        return None
    return {user["user_id"], *team_ids(db, user["user_id"])}


def reviewable_requests(db: Session, user: dict) -> list[GoalProgressRequest]:
    pending = (
        db.query(GoalProgressRequest)
        .filter(GoalProgressRequest.status == "pending")
        .order_by(GoalProgressRequest.created_at)
        .all()
    )
    return [request for request in pending if can_review(db, user, request)]


def history(db: Session, user: dict, goal_id: str) -> list[GoalProgressRequest]:
    goal = get_goal_or_404(db, goal_id)
    owners = visible_owner_ids(db, user)
    if owners is not None and goal.employee_id not in owners:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Meta não encontrada.")
    return (
        db.query(GoalProgressRequest)
        .filter(GoalProgressRequest.goal_id == goal_id)
        .order_by(GoalProgressRequest.created_at.desc())
        .all()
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
    # Meta concluída ainda aceita correção; só a cancelada fica fechada.
    if goal.status == "cancelled":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Meta cancelada não recebe progresso."
        )
    if goal.accepted_at is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Aceite a meta antes de informar o progresso."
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


def can_review(db: Session, user: dict, request: GoalProgressRequest) -> bool:
    """Aprova o supervisor no organograma ou quem tem goals.update, nunca o autor."""
    if request.requested_by_id == user["user_id"]:
        return False
    goal = db.get(Goal, request.goal_id)
    return (
        goal.employee_id in team_ids(db, user["user_id"])
        or has_permission(db, user, "goals.update")
    )


def review(
    db: Session, user: dict, request_id: str, approve: bool, comment: str | None
) -> GoalProgressRequest:
    request = db.get(GoalProgressRequest, request_id)
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pedido de progresso não encontrado.")
    if not can_review(db, user, request):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Só o supervisor da pessoa ou quem altera metas pode revisar este pedido.",
        )
    if request.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Este pedido já foi revisado.")

    goal = db.get(Goal, request.goal_id)
    before = {"request": snapshot(request), "goal": snapshot(goal)}
    request.status = "approved" if approve else "rejected"
    request.reviewer_id = user["user_id"]
    request.review_comment = (comment or "").strip() or None
    request.reviewed_at = datetime.utcnow()
    if approve:
        goal.current_value = request.requested_value
        settle_status(goal)
    record_audit(
        db, f"goal.progress_{request.status}", "goal_progress", request.id,
        before, {"request": snapshot(request), "goal": snapshot(goal)},
        actor_id=user["user_id"],
    )
    db.commit()
    db.refresh(request)
    return request


def settle_status(goal: Goal) -> None:
    """Meta não cancelada fica concluída quando o valor atinge o alvo."""
    if goal.status != "cancelled":
        goal.status = "completed" if goal.current_value >= goal.target_value else "active"


def update_goal(db: Session, goal_id: str, changes: dict) -> Goal:
    goal = get_goal_or_404(db, goal_id)
    before = snapshot(goal)
    if "title" in changes and changes["title"] is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Informe o título da meta.")
    if "target_value" in changes and changes["target_value"] is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Informe o valor-alvo.")

    start = changes.get("start_date", goal.start_date)
    due = changes.get("due_date", goal.due_date)
    if start and due and due < start:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "O prazo final não pode ser anterior à data inicial.",
        )

    # Mudar o que foi combinado reabre o aceite; a trilha guarda o anterior.
    agreed = ("title", "target_value", "unit", "start_date", "due_date")
    before = {field: getattr(goal, field) for field in agreed}
    for field in ("title", "description", "target_value", "unit", "start_date", "due_date"):
        if field in changes:
            value = changes[field]
            setattr(goal, field, value.strip() if isinstance(value, str) else value)
    if any(getattr(goal, field) != before[field] for field in agreed):
        goal.accepted_at = None
    if "status" in changes and changes["status"]:
        goal.status = changes["status"]
    settle_status(goal)
    after = snapshot(goal)
    if before != after:
        record_audit(db, "goal.updated", "goal", goal.id, before, after)
    db.commit()
    db.refresh(goal)
    return goal


def delete_goal(db: Session, goal_id: str) -> None:
    goal = get_goal_or_404(db, goal_id)
    record_audit(db, "goal.deleted", "goal", goal.id, snapshot(goal), None)
    db.query(GoalAcceptance).filter(GoalAcceptance.goal_id == goal_id).delete(
        synchronize_session=False
    )
    db.query(GoalProgressRequest).filter(
        GoalProgressRequest.goal_id == goal_id
    ).delete(synchronize_session=False)
    db.delete(goal)
    db.commit()


def accept_goal(db: Session, user: dict, goal_id: str) -> Goal:
    goal = get_goal_or_404(db, goal_id)
    if goal.employee_id != user["user_id"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Só o dono da meta pode aceitá-la.")
    if goal.status == "cancelled":
        raise HTTPException(status.HTTP_409_CONFLICT, "Meta cancelada não pode ser aceita.")
    if goal.accepted_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Esta meta já foi aceita.")
    before = snapshot(goal)
    now = datetime.utcnow()
    goal.accepted_at = now
    db.add(GoalAcceptance(
        goal_id=goal.id, employee_id=goal.employee_id, title=goal.title,
        target_value=goal.target_value, unit=goal.unit, start_date=goal.start_date,
        due_date=goal.due_date, accepted_at=now,
    ))
    record_audit(
        db, "goal.accepted", "goal", goal.id, before, snapshot(goal),
        actor_id=user["user_id"],
    )
    db.commit()
    db.refresh(goal)
    return goal


def acceptances(db: Session, user: dict, goal_id: str) -> list[GoalAcceptance]:
    history(db, user, goal_id)  # mesma regra de quem pode ver a meta
    return (
        db.query(GoalAcceptance)
        .filter(GoalAcceptance.goal_id == goal_id)
        .order_by(GoalAcceptance.accepted_at.desc())
        .all()
    )

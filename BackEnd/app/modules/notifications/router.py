from datetime import date, timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.modules.assessment.assessment_360.service import pending_assessments_for_user
from app.modules.goals.models import Goal
from app.modules.goals.progress import name_of, reviewable_requests
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/notifications", tags=["Notificações"])


def decimal(value: float) -> str:
    """Número no formato brasileiro, sem casas sobrando: 6.8 vira 6,8."""
    return f"{value:g}".replace(".", ",")


class NotificationResponse(BaseModel):
    id: str
    text: str
    detail: str
    href: str


@router.get("/", response_model=list[NotificationResponse])
def list_notifications(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["user_id"]
    today = date.today()
    horizon = today + timedelta(days=7)

    notifications = [
        NotificationResponse(
            id=f"assessment-{item['assessment_id']}",
            text=f"Avaliação de {item['employee_name']} pendente",
            detail="Responder avaliação 360°",
            href="/assessments",
        )
        for item in pending_assessments_for_user(db, user_id)
    ]
    goals = (
        db.query(Goal)
        .filter(
            Goal.employee_id == user_id,
            Goal.status == "active",
            Goal.due_date.is_not(None),
            Goal.due_date <= horizon,
        )
        .order_by(Goal.due_date)
        .all()
    )
    for goal in goals:
        overdue = goal.due_date < today
        notifications.append(
            NotificationResponse(
                id=f"goal-{goal.id}",
                text=f"Meta {'atrasada' if overdue else 'com prazo próximo'}: {goal.title}",
                detail=(
                    f"{'Venceu em' if overdue else 'Prazo'}: "
                    f"{goal.due_date.strftime('%d/%m/%Y')}"
                ),
                href="/goals",
            )
        )
    for request in reviewable_requests(db, current_user):
        goal = db.get(Goal, request.goal_id)
        notifications.append(
            NotificationResponse(
                id=f"goal-progress-{request.id}",
                text=f"Aprovar progresso de {name_of(db, goal.employee_id)}",
                detail=f"{goal.title}: {decimal(request.previous_value)} → {decimal(request.requested_value)}",
                href="/goals",
            )
        )
    return notifications

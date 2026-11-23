from datetime import date, timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.modules.assessment.assessment_360.service import pending_assessments_for_user
from app.modules.documents.service import awaiting_review
from app.modules.goals.models import Goal
from app.modules.goals.progress import name_of, reviewable_requests
from app.modules.people.models import Employee
from app.modules.performance.service import calculate_nine_box
from app.modules.permissions.service import has_permission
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
    to_accept = (
        db.query(Goal)
        .filter(
            Goal.employee_id == user_id,
            Goal.status != "cancelled",
            Goal.accepted_at.is_(None),
        )
        .order_by(Goal.created_at)
        .all()
    )
    for goal in to_accept:
        notifications.append(
            NotificationResponse(
                id=f"goal-accept-{goal.id}",
                text=f"Aceitar meta: {goal.title}",
                detail="A meta só vale depois do seu aceite",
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
    for document in awaiting_review(db, current_user):
        stage = "gestor" if document.status == "pending_supervisor" else "gerente"
        author = document.uploaded_by.full_name if document.uploaded_by else "autor"
        notifications.append(
            NotificationResponse(
                id=f"document-{document.id}",
                text=f"Aprovar documento: {document.name}",
                detail=f"Etapa do {stage} · {author}",
                href="/documentos",
            )
        )
    if has_permission(db, current_user, "nine_box.view"):
        notifications.extend(incongruence_alerts(db))
    return notifications


def incongruence_alerts(db: Session) -> list[NotificationResponse]:
    """Estrela com menos de 6 meses de casa vai para a Banca de Calibração."""
    alerts = []
    for employee in db.query(Employee).filter(Employee.is_active.is_(True)).order_by(Employee.full_name):
        result = calculate_nine_box(db, employee.id)
        if result["incongruent"]:
            months = result["tenure_months"]
            alerts.append(
                NotificationResponse(
                    id=f"incongruence-{employee.id}",
                    text=f"Incongruência: {employee.full_name} é Estrela com {months} {'mês' if months == 1 else 'meses'} de casa",
                    detail="Levar à Banca de Calibração de Rampa",
                    href="/nine-box",
                )
            )
    return alerts

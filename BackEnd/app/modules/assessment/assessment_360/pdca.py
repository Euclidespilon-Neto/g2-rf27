"""Plano de desenvolvimento (PDCA) de uma Avaliação 360°."""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.people.organization import team_ids
from app.modules.permissions.service import has_permission

from .models import Assessment360
from .schemas import PDCAUpdate


def can_edit_plan(db: Session, user: dict, assessment: Assessment360) -> bool:
    """Monta o plano o supervisor no organograma ou quem altera ciclos (RH)."""
    return (
        assessment.employee_id in team_ids(db, user["user_id"])
        or has_permission(db, user, "assessments.update")
    )


def save_plan(db: Session, user: dict, assessment: Assessment360, payload: PDCAUpdate) -> Assessment360:
    plan = payload.model_dump(mode="json")
    if not can_edit_plan(db, user, assessment):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Você não pode alterar este plano de desenvolvimento."
        )
    assessment.pdca = plan
    db.commit()
    db.refresh(assessment)
    return assessment

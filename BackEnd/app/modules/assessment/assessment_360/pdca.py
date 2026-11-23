"""Plano de desenvolvimento (PDCA) de uma Avaliação 360°."""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.audit import record_audit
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


def only_marks_completed(current: dict, plan: dict) -> bool:
    """O avaliado só pode mudar o campo concluída de cada ação."""
    before = current.get("development_actions", [])
    after = plan["development_actions"]
    same_texts = len(before) == len(after) and all(
        (old.get("competency"), old.get("action"), old.get("deadline"))
        == (new["competency"], new["action"], new["deadline"])
        for old, new in zip(before, after)
    )
    return (
        same_texts
        and current.get("current_stage") == plan["current_stage"]
        and current.get("objectives", []) == plan["objectives"]
    )


def save_plan(db: Session, user: dict, assessment: Assessment360, payload: PDCAUpdate) -> Assessment360:
    plan = payload.model_dump(mode="json")
    if not can_edit_plan(db, user, assessment):
        is_owner = assessment.employee_id == user["user_id"]
        if not (is_owner and only_marks_completed(assessment.pdca or {}, plan)):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Só o gestor monta o plano. Você pode marcar as ações que concluiu."
                if is_owner
                else "Você não pode alterar este plano de desenvolvimento.",
            )
    before = assessment.pdca
    assessment.pdca = plan
    if before != plan:
        record_audit(
            db, "assessment.pdca_updated", "assessment_360",
            assessment.id, before, plan, actor_id=user["user_id"],
        )
    db.commit()
    db.refresh(assessment)
    return assessment

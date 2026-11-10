"""Fluxo de aprovação: autor envia, gestor aprova, gerente aprova, publica."""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.people.models import Employee
from app.modules.procedures.models import Procedure, ProcedureReview

PENDING = ("pending_supervisor", "pending_manager")


def active(db: Session, employee_id: str | None) -> Employee | None:
    employee = db.get(Employee, employee_id) if employee_id else None
    return employee if employee is not None and employee.is_active else None


def chain(db: Session, author_id: str | None) -> list[tuple[str, str]]:
    """Etapas pela hierarquia do autor; quem falta na cadeia é pulado."""
    author = db.get(Employee, author_id) if author_id else None
    supervisor = active(db, author.manager_id) if author else None
    if supervisor is None:
        return []
    steps = [("pending_supervisor", supervisor.id)]
    manager = active(db, supervisor.manager_id)
    if manager is not None and manager.id != author_id:
        steps.append(("pending_manager", manager.id))
    return steps


def expected_reviewer(db: Session, procedure: Procedure) -> str | None:
    return dict(chain(db, procedure.created_by_id)).get(procedure.status)


def can_review(db: Session, user: dict, procedure: Procedure, hr: bool) -> bool:
    if procedure.status not in PENDING or procedure.created_by_id == user["user_id"]:
        return False
    return hr or expected_reviewer(db, procedure) == user["user_id"]


def record(db: Session, procedure: Procedure, user: dict, action: str, comment: str | None = None):
    procedure.reviews.append(ProcedureReview(
        reviewer_id=user["user_id"], action=action, stage=procedure.status,
        comment=(comment or "").strip() or None,
    ))


def advance(db: Session, procedure: Procedure) -> str:
    """Próxima situação depois da etapa atual (ou do envio)."""
    steps = [stage for stage, _ in chain(db, procedure.created_by_id)]
    if procedure.status in steps:
        position = steps.index(procedure.status) + 1
        return steps[position] if position < len(steps) else "published"
    return steps[0] if steps else "published"


def submit(db: Session, user: dict, procedure: Procedure, hr: bool) -> Procedure:
    if procedure.created_by_id != user["user_id"] and not hr:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Só quem escreveu pode enviar para aprovação.")
    if procedure.status not in ("draft", "rejected"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Só rascunhos e devolvidos podem ser enviados.")
    record(db, procedure, user, "submitted")
    procedure.status = advance(db, procedure)
    db.commit()
    db.refresh(procedure)
    return procedure


def decide(db: Session, user: dict, procedure: Procedure, hr: bool, approve: bool, comment: str | None) -> Procedure:
    if procedure.status not in PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, "Este procedimento não está aguardando aprovação.")
    if not can_review(db, user, procedure, hr):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Só o gestor ou o gerente desta etapa, ou o RH, pode aprovar ou devolver.",
        )
    record(db, procedure, user, "approved" if approve else "rejected", comment)
    procedure.status = advance(db, procedure) if approve else "rejected"
    db.commit()
    db.refresh(procedure)
    return procedure

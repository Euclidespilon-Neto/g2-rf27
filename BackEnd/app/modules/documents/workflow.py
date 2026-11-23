"""Aprovação da documentação: o autor envia, o gestor aprova, o gerente aprova e publica."""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.documents.models import Document, DocumentReview
from app.modules.people.models import Employee
from app.modules.permissions.service import has_permission

PENDING = ("pending_supervisor", "pending_manager")
PUBLISHED = "published"
REJECTED = "rejected"


def is_approver(db: Session, user: dict) -> bool:
    """documents.update (RH) aprova em qualquer etapa e publica direto o que envia."""
    return has_permission(db, user, "documents.update")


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


def expected_reviewer(db: Session, document: Document) -> str | None:
    return dict(chain(db, document.uploaded_by_id)).get(document.status)


def can_review(db: Session, user: dict, document: Document) -> bool:
    if document.status not in PENDING or document.uploaded_by_id == user["user_id"]:
        return False
    return expected_reviewer(db, document) == user["user_id"] or is_approver(db, user)


def record(document: Document, user: dict, action: str, comment: str | None = None) -> None:
    document.reviews.append(DocumentReview(
        reviewer_id=user["user_id"], action=action, stage=document.status,
        comment=(comment or "").strip() or None,
    ))


def next_status(db: Session, document: Document) -> str:
    """Situação depois da aprovação da etapa atual."""
    steps = [stage for stage, _ in chain(db, document.uploaded_by_id)]
    position = steps.index(document.status) + 1 if document.status in steps else len(steps)
    return steps[position] if position < len(steps) else PUBLISHED


def submit(db: Session, user: dict, document: Document) -> None:
    """Envio e reenvio: volta para a primeira etapa; o RH publica direto."""
    steps = chain(db, document.uploaded_by_id)
    document.status = PUBLISHED if is_approver(db, user) or not steps else steps[0][0]
    record(document, user, "submitted")


def decide(db: Session, user: dict, document: Document, approve: bool, comment: str | None) -> Document:
    if document.status not in PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, "Este documento não está aguardando aprovação.")
    if not can_review(db, user, document):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Só o gestor ou o gerente desta etapa, ou o RH, pode aprovar ou devolver.",
        )
    record(document, user, "approved" if approve else "rejected", comment)
    document.status = next_status(db, document) if approve else REJECTED
    db.commit()
    db.refresh(document)
    return document

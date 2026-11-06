from fastapi import HTTPException, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.modules.areas.models import Area
from app.modules.people.models import Employee
from app.modules.permissions.service import has_permission
from app.modules.procedures.models import Procedure
from app.modules.procedures.schemas import (
    ProcedureCreate,
    ProcedureResponse,
    ProcedureUpdate,
)


def to_response(procedure: Procedure) -> ProcedureResponse:
    return ProcedureResponse(
        id=procedure.id,
        title=procedure.title,
        summary=procedure.summary,
        category=procedure.category,
        area_id=procedure.area_id,
        area_name=procedure.area.name if procedure.area else None,
        status=procedure.status,
        content=procedure.content,
        version=procedure.version,
        created_by_id=procedure.created_by_id,
        updated_by_id=procedure.updated_by_id,
        updated_by_name=procedure.updated_by.full_name if procedure.updated_by else None,
        created_at=procedure.created_at,
        updated_at=procedure.updated_at,
    )


def visible_query(db: Session, user: dict):
    """Sem procedures.view: publicados gerais e da própria área, mais os próprios."""
    query = db.query(Procedure)
    if has_permission(db, user, "procedures.view"):
        return query
    employee = db.get(Employee, user["user_id"])
    areas = [Procedure.area_id.is_(None)]
    if employee and employee.area_id:
        areas.append(Procedure.area_id == employee.area_id)
    return query.filter(
        or_(
            and_(Procedure.status == "published", or_(*areas)),
            Procedure.created_by_id == user["user_id"],
        )
    )


def list_procedures(
    db: Session,
    user: dict,
    q: str | None = None,
    area_id: str | None = None,
    status_filter: str | None = None,
) -> list[Procedure]:
    query = visible_query(db, user)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Procedure.title.ilike(term),
                Procedure.summary.ilike(term),
                Procedure.category.ilike(term),
                Procedure.content.ilike(term),
            )
        )
    if area_id:
        query = query.filter(Procedure.area_id == area_id)
    if status_filter:
        query = query.filter(Procedure.status == status_filter)
    return query.order_by(Procedure.updated_at.desc()).all()


def get_visible_or_404(db: Session, user: dict, procedure_id: str) -> Procedure:
    procedure = visible_query(db, user).filter(Procedure.id == procedure_id).first()
    if procedure is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Procedimento não encontrado.")
    return procedure


def ensure_area_exists(db: Session, area_id: str | None) -> None:
    if area_id and db.get(Area, area_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área não encontrada.")


def create_procedure(db: Session, user: dict, payload: ProcedureCreate) -> Procedure:
    ensure_area_exists(db, payload.area_id)
    procedure = Procedure(
        **payload.model_dump(),
        created_by_id=user["user_id"],
        updated_by_id=user["user_id"],
    )
    db.add(procedure)
    db.commit()
    db.refresh(procedure)
    return procedure


def update_procedure(
    db: Session, user: dict, procedure_id: str, payload: ProcedureUpdate
) -> Procedure:
    procedure = get_visible_or_404(db, user, procedure_id)
    changes = payload.model_dump(exclude_unset=True)
    ensure_area_exists(db, changes.get("area_id"))
    if "content" in changes and changes["content"] != procedure.content:
        procedure.version += 1
    for field, value in changes.items():
        setattr(procedure, field, value)
    procedure.updated_by_id = user["user_id"]
    db.commit()
    db.refresh(procedure)
    return procedure


def delete_procedure(db: Session, user: dict, procedure_id: str) -> None:
    procedure = get_visible_or_404(db, user, procedure_id)
    if procedure.created_by_id != user["user_id"] and not has_permission(
        db, user, "procedures.delete"
    ):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Só quem criou o procedimento ou tem permissão de exclusão pode excluí-lo.",
        )
    db.delete(procedure)
    db.commit()

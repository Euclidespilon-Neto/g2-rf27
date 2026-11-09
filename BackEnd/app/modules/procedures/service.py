from fastapi import HTTPException, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.modules.areas.models import Area
from app.modules.people.models import Employee
from app.modules.people.organization import team_ids
from app.modules.permissions.service import has_permission
from app.modules.procedures import workflow
from app.modules.procedures.models import Procedure, ProcedureCategory
from app.modules.procedures.schemas import (
    ProcedureCreate,
    ProcedureResponse,
    ProcedureReviewItem,
    ProcedureUpdate,
)


def to_response(db: Session, procedure: Procedure) -> ProcedureResponse:
    reviewer_id = workflow.expected_reviewer(db, procedure) if procedure.status in workflow.PENDING else None
    reviewer = db.get(Employee, reviewer_id) if reviewer_id else None
    rejections = [r for r in procedure.reviews if r.action == "rejected"]
    return ProcedureResponse(
        id=procedure.id,
        title=procedure.title,
        summary=procedure.summary,
        category=procedure.category_ref.name if procedure.category_ref else None,
        category_id=procedure.category_id,
        area_id=procedure.area_id,
        area_name=procedure.area.name if procedure.area else None,
        status=procedure.status,
        content=procedure.content,
        version=procedure.version,
        created_by_id=procedure.created_by_id,
        created_by_name=procedure.created_by.full_name if procedure.created_by else None,
        updated_by_id=procedure.updated_by_id,
        updated_by_name=procedure.updated_by.full_name if procedure.updated_by else None,
        created_at=procedure.created_at,
        updated_at=procedure.updated_at,
        current_reviewer_name=(
            reviewer.full_name if reviewer
            else "RH" if procedure.status in workflow.PENDING else None
        ),
        rejection_reason=rejections[-1].comment if procedure.status == "rejected" and rejections else None,
        reviews=[
            ProcedureReviewItem(
                action=r.action, stage=r.stage, comment=r.comment, created_at=r.created_at,
                reviewer_name=r.reviewer.full_name if r.reviewer else None,
            )
            for r in procedure.reviews
        ],
    )


def visible_query(db: Session, user: dict):
    """Sem procedures.view: publicados gerais e da própria área, os próprios
    e os da equipe que aguardam aprovação."""
    query = db.query(Procedure)
    if has_permission(db, user, "procedures.view"):
        return query
    employee = db.get(Employee, user["user_id"])
    areas = [Procedure.area_id.is_(None)]
    if employee and employee.area_id:
        areas.append(Procedure.area_id == employee.area_id)
    # Gestor e gerente veem os procedimentos da equipe que aguardam aprovação.
    team = team_ids(db, user["user_id"])
    return query.filter(
        or_(
            and_(Procedure.status == "published", or_(*areas)),
            Procedure.created_by_id == user["user_id"],
            and_(Procedure.status.in_(workflow.PENDING), Procedure.created_by_id.in_(team)),
        )
    )


def list_procedures(
    db: Session,
    user: dict,
    q: str | None = None,
    area_id: str | None = None,
    status_filter: str | None = None,
    category_id: str | None = None,
) -> list[Procedure]:
    query = visible_query(db, user)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Procedure.title.ilike(term),
                Procedure.summary.ilike(term),
                Procedure.category_id.in_(
                    db.query(ProcedureCategory.id).filter(ProcedureCategory.name.ilike(term))
                ),
                Procedure.content.ilike(term),
            )
        )
    if area_id:
        query = query.filter(Procedure.area_id == area_id)
    if status_filter:
        query = query.filter(Procedure.status == status_filter)
    if category_id:
        query = query.filter(Procedure.category_id == category_id)
    return query.order_by(Procedure.updated_at.desc()).all()


def get_visible_or_404(db: Session, user: dict, procedure_id: str) -> Procedure:
    procedure = visible_query(db, user).filter(Procedure.id == procedure_id).first()
    if procedure is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Procedimento não encontrado.")
    return procedure


def ensure_area_exists(db: Session, area_id: str | None) -> None:
    if area_id and db.get(Area, area_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área não encontrada.")


def ensure_category_exists(db: Session, category_id: str | None) -> None:
    if category_id and db.get(ProcedureCategory, category_id) is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Escolha uma categoria cadastrada."
        )


def backfill_categories(db: Session) -> int:
    """Liga procedimentos com categoria em texto (versão antiga) a categorias
    cadastradas, criando as que faltarem. Roda no startup e é idempotente."""
    linked = 0
    pending = (
        db.query(Procedure)
        .filter(Procedure.category_id.is_(None), Procedure.category.isnot(None))
        .all()
    )
    for procedure in pending:
        name = " ".join(procedure.category.split())
        if len(name) < 2:
            continue
        category = (
            db.query(ProcedureCategory).filter(ProcedureCategory.name.ilike(name)).first()
        )
        if category is None:
            category = ProcedureCategory(name=name)
            db.add(category)
            db.flush()
        procedure.category_id = category.id
        linked += 1
    db.commit()
    return linked


def is_hr(db: Session, user: dict) -> bool:
    """Quem tem procedures.view escolhe qualquer área e revisa qualquer etapa."""
    return has_permission(db, user, "procedures.view")


def allowed_area(db: Session, user: dict, requested: str | None) -> str | None:
    """Colaborador só escreve para a própria área; o RH escolhe qualquer uma."""
    ensure_area_exists(db, requested)
    if is_hr(db, user):
        return requested
    employee = db.get(Employee, user["user_id"])
    if employee is None or not employee.area_id:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Você precisa estar numa área para escrever procedimentos. Fale com o RH.",
        )
    if requested is not None and requested != employee.area_id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Você só pode escrever procedimentos da sua área."
        )
    return employee.area_id


def create_procedure(db: Session, user: dict, payload: ProcedureCreate) -> Procedure:
    data = payload.model_dump()
    data["area_id"] = allowed_area(db, user, payload.area_id)
    ensure_category_exists(db, payload.category_id)
    # Todo procedimento nasce como rascunho e só publica depois da aprovação.
    procedure = Procedure(
        **data,
        status="draft",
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
    if procedure.created_by_id != user["user_id"] and not is_hr(db, user):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Só quem escreveu o procedimento ou o RH pode editá-lo."
        )
    changes = payload.model_dump(exclude_unset=True)
    if "area_id" in changes:
        changes["area_id"] = allowed_area(db, user, changes["area_id"])
    ensure_category_exists(db, changes.get("category_id"))
    if "content" in changes and changes["content"] != procedure.content:
        procedure.version += 1
    for field, value in changes.items():
        setattr(procedure, field, value)
    # Qualquer mudança volta para rascunho e precisa ser enviada de novo.
    if changes:
        procedure.status = "draft"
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


def awaiting_review(db: Session, user: dict) -> list[Procedure]:
    """Procedimentos que esperam a aprovação desta pessoa."""
    hr = is_hr(db, user)
    pending = (
        db.query(Procedure)
        .filter(Procedure.status.in_(workflow.PENDING))
        .order_by(Procedure.updated_at)
        .all()
    )
    return [p for p in pending if workflow.can_review(db, user, p, hr)]

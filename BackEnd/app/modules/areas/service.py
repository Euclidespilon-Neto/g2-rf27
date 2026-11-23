from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.audit import record_audit
from app.modules.areas.models import Area
from app.modules.documents.models import Document
from app.modules.areas.schemas import AreaCreate, AreaMember, AreaResponse, AreaUpdate
from app.modules.people.models import Employee
from app.modules.people.organization import record_snapshot


def to_response(db: Session, area: Area) -> AreaResponse:
    members = (
        db.query(Employee)
        .filter(Employee.area_id == area.id)
        .order_by(Employee.full_name)
        .all()
    )
    return AreaResponse(
        id=area.id,
        name=area.name,
        description=area.description,
        members=[
            AreaMember(id=e.id, full_name=e.full_name, email=e.email) for e in members
        ],
        created_at=area.created_at,
        updated_at=area.updated_at,
    )


def get_area_or_404(db: Session, area_id: str) -> Area:
    area = db.get(Area, area_id)
    if area is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área não encontrada.")
    return area


def get_employee_or_404(db: Session, employee_id: str) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Colaborador não encontrado.")
    return employee


def ensure_unique_name(db: Session, name: str, area_id: str | None = None):
    query = db.query(Area).filter(Area.name.ilike(name))
    if area_id:
        query = query.filter(Area.id != area_id)
    if query.first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma área com este nome.")


def list_areas(db: Session) -> list[Area]:
    return db.query(Area).order_by(Area.name).all()


def create_area(db: Session, payload: AreaCreate) -> Area:
    ensure_unique_name(db, payload.name)
    area = Area(name=payload.name, description=payload.description)
    db.add(area)
    db.commit()
    db.refresh(area)
    return area


def update_area(db: Session, area_id: str, payload: AreaUpdate) -> Area:
    area = get_area_or_404(db, area_id)
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("name"):
        ensure_unique_name(db, changes["name"], area_id)
        if area.name != changes["name"]:
            area.name = changes["name"]
            for employee in db.query(Employee).filter(Employee.area_id == area_id):
                record_snapshot(db, employee)
    if "description" in changes:
        area.description = changes["description"]
    db.commit()
    db.refresh(area)
    return area


def delete_area(db: Session, area_id: str) -> None:
    area = get_area_or_404(db, area_id)
    if db.query(Employee).filter(Employee.area_id == area_id).first():
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Esta área tem colaboradores. Mova-os para outra área antes de excluir.",
        )
    if db.query(Document).filter(Document.area_id == area_id).first():
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Esta área tem documentos. Exclua-os ou mova-os antes de excluir a área.",
        )
    db.delete(area)
    db.commit()


def add_member(db: Session, area_id: str, employee_id: str) -> Area:
    """Cada colaborador fica em uma área só: adicionar move de onde estava."""
    area = get_area_or_404(db, area_id)
    employee = get_employee_or_404(db, employee_id)
    if employee.area_id != area.id:
        before = {"area_id": employee.area_id}
        employee.area_id = area.id
        record_snapshot(db, employee)
        record_audit(db, "employee.area_changed", "employee", employee.id, before, {"area_id": area.id})
    db.commit()
    return area


def remove_member(db: Session, area_id: str, employee_id: str) -> Area:
    area = get_area_or_404(db, area_id)
    employee = get_employee_or_404(db, employee_id)
    if employee.area_id != area_id:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Colaborador não faz parte desta área."
        )
    before = {"area_id": employee.area_id}
    employee.area_id = None
    record_snapshot(db, employee)
    record_audit(db, "employee.area_changed", "employee", employee.id, before, {"area_id": None})
    db.commit()
    return area

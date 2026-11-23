from datetime import date, datetime, time

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.audit import record_audit
from app.modules.areas.models import Area
from app.modules.people.models import Employee, EmployeeOrganizationHistory


def ensure_area_exists(db: Session, area_id: str | None) -> None:
    if area_id and db.get(Area, area_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Área não encontrada.")


def ensure_valid_manager(db: Session, employee_id: str | None, manager_id: str | None) -> None:
    """O supervisor precisa existir, estar ativo e não pode fechar um ciclo."""
    if not manager_id:
        return
    if manager_id == employee_id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "O colaborador não pode ser supervisor de si mesmo.",
        )
    manager = db.get(Employee, manager_id)
    if manager is None or not manager.is_active:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Supervisor não encontrado."
        )
    if employee_id is None:
        return

    # Sobe a cadeia a partir do novo supervisor: se passar pelo colaborador,
    # ele viraria supervisor de quem o supervisiona.
    seen = set()
    current = manager
    while current is not None and current.id not in seen:
        if current.id == employee_id:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                f"{manager.full_name} está abaixo deste colaborador no organograma.",
            )
        seen.add(current.id)
        current = db.get(Employee, current.manager_id) if current.manager_id else None


def team_ids(db: Session, manager_id: str) -> set[str]:
    """Todos os ativos abaixo da pessoa no organograma, em qualquer nível."""
    reports: dict[str, list[str]] = {}
    for employee_id, boss_id in (
        db.query(Employee.id, Employee.manager_id)
        .filter(Employee.is_active.is_(True), Employee.manager_id.isnot(None))
    ):
        reports.setdefault(boss_id, []).append(employee_id)

    team: set[str] = set()
    pending = [manager_id]
    while pending:
        for employee_id in reports.get(pending.pop(), []):
            if employee_id not in team and employee_id != manager_id:
                team.add(employee_id)
                pending.append(employee_id)
    return team


def record_snapshot(db: Session, employee: Employee) -> None:
    area = db.get(Area, employee.area_id) if employee.area_id else None
    db.add(EmployeeOrganizationHistory(
        employee_id=employee.id,
        area_id=employee.area_id,
        area_name=area.name if area else None,
        manager_id=employee.manager_id,
        is_active=employee.is_active,
        effective_at=datetime.utcnow(),
    ))


def initialize_history(db: Session) -> None:
    known = {
        employee_id
        for (employee_id,) in db.query(EmployeeOrganizationHistory.employee_id).distinct()
    }
    for employee in db.query(Employee).all():
        if employee.id not in known:
            record_snapshot(db, employee)
    db.commit()


def org_chart(db: Session, as_of: date | None = None) -> list[Employee | dict[str, object]]:
    if as_of is None:
        return (
            db.query(Employee)
            .filter(Employee.is_active.is_(True))
            .order_by(Employee.full_name)
            .all()
        )

    start = db.query(func.min(EmployeeOrganizationHistory.effective_at)).scalar()
    if start is None:
        if not db.query(Employee).first():
            return []
        raise HTTPException(status.HTTP_409_CONFLICT, "Histórico ainda não inicializado.")
    if as_of < start.date():
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Histórico disponível a partir de {start.date().isoformat()}.",
        )

    cutoff = datetime.combine(as_of, time.max)
    snapshots = (
        db.query(EmployeeOrganizationHistory)
        .filter(EmployeeOrganizationHistory.effective_at <= cutoff)
        .order_by(EmployeeOrganizationHistory.effective_at.desc())
        .all()
    )
    latest = {}
    for snapshot in snapshots:
        latest.setdefault(snapshot.employee_id, snapshot)

    employees = {employee.id: employee for employee in db.query(Employee).all()}
    result = [
        {
            "id": employee.id,
            "full_name": employee.full_name,
            "email": employee.email,
            "position": employee.position,
            "area_id": snapshot.area_id,
            "area_name": snapshot.area_name,
            "manager_id": snapshot.manager_id,
        }
        for employee_id, snapshot in latest.items()
        if snapshot.is_active and (employee := employees.get(employee_id)) is not None
    ]
    return sorted(result, key=lambda person: person["full_name"].casefold())


def update_organization(db: Session, employee_id: str, changes: dict) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Colaborador não encontrado.")
    previous = (employee.area_id, employee.manager_id)
    if "area_id" in changes:
        ensure_area_exists(db, changes["area_id"])
        employee.area_id = changes["area_id"]
    if "manager_id" in changes:
        ensure_valid_manager(db, employee_id, changes["manager_id"])
        employee.manager_id = changes["manager_id"]
    if previous != (employee.area_id, employee.manager_id):
        record_snapshot(db, employee)
        record_audit(
            db, "employee.organization.updated", "employee", employee.id,
            {"area_id": previous[0], "manager_id": previous[1]},
            {"area_id": employee.area_id, "manager_id": employee.manager_id},
        )
    db.commit()
    db.refresh(employee)
    return employee

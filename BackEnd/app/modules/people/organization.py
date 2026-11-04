from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.areas.models import Area
from app.modules.people.models import Employee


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


def org_chart(db: Session) -> list[Employee]:
    return (
        db.query(Employee)
        .filter(Employee.is_active.is_(True))
        .order_by(Employee.full_name)
        .all()
    )


def update_organization(db: Session, employee_id: str, changes: dict) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Colaborador não encontrado.")
    if "area_id" in changes:
        ensure_area_exists(db, changes["area_id"])
        employee.area_id = changes["area_id"]
    if "manager_id" in changes:
        ensure_valid_manager(db, employee_id, changes["manager_id"])
        employee.manager_id = changes["manager_id"]
    db.commit()
    db.refresh(employee)
    return employee

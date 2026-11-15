import calendar
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.attendance.models import AttendanceOccurrence
from app.modules.people.models import Employee
from app.modules.people.organization import team_ids
from app.modules.permissions.service import effective_permissions
from app.shared.dependencies import HR_ROLES


def visible_employee_ids(db: Session, user: dict) -> set[str] | None:
    """None quando a pessoa vê a presença de todos; senão, ela e a equipe."""
    if "attendance.view" in effective_permissions(db, user):
        return None
    return {user["user_id"], *team_ids(db, user["user_id"])}


def ensure_can_view(db: Session, user: dict, employee_id: str) -> None:
    visible = visible_employee_ids(db, user)
    if visible is not None and employee_id not in visible:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Você só vê a presença da sua equipe.",
        )


def ensure_not_self(user: dict, employee_id: str) -> None:
    if employee_id == user["user_id"]:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Ninguém lança nem altera a própria presença. Peça para outra pessoa do RH.",
        )


def ensure_hr_role(user: dict) -> None:
    if str(user.get("role", "")).lower() not in HR_ROLES:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Somente RH e administradores podem registrar ou alterar ocorrências.",
        )


def get_occurrence(db: Session, occurrence_id: str) -> AttendanceOccurrence:
    occurrence = db.get(AttendanceOccurrence, occurrence_id)
    if occurrence is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ocorrência não encontrada.")
    return occurrence


def to_response(occurrence: AttendanceOccurrence) -> dict:
    return {
        "id": occurrence.id,
        "employee_id": occurrence.employee_id,
        "employee_name": occurrence.employee.full_name if occurrence.employee else None,
        "occurrence_date": occurrence.occurrence_date,
        "occurrence_type": occurrence.occurrence_type,
        "duration_hours": occurrence.duration_hours,
        "is_justified": occurrence.is_justified,
        "notes": occurrence.notes,
        "registered_by_name": (
            occurrence.registered_by.full_name if occurrence.registered_by else None
        ),
        "created_at": occurrence.created_at,
    }


def month_range(month: str) -> tuple[date, date]:
    year, number = (int(part) for part in month.split("-"))
    return date(year, number, 1), date(year, number, calendar.monthrange(year, number)[1])


def totals(occurrences: list[AttendanceOccurrence]) -> dict:
    absences = [o for o in occurrences if o.occurrence_type == "absence"]
    return {
        "absence_hours": round(sum(o.duration_hours for o in absences), 2),
        "justified_absence_hours": round(
            sum(o.duration_hours for o in absences if o.is_justified), 2
        ),
        "unjustified_absence_hours": round(
            sum(o.duration_hours for o in absences if not o.is_justified), 2
        ),
        "lateness_hours": round(
            sum(o.duration_hours for o in occurrences if o.occurrence_type == "lateness"), 2
        ),
        "occurrences_count": len(occurrences),
    }


def absenteeism(absence_hours: float, planned_hours: float | None) -> float | None:
    if not planned_hours or planned_hours <= 0:
        return None
    return round((absence_hours / planned_hours) * 100, 2)


def calculate_p1(
    db: Session,
    employee_id: str,
    start_date: date,
    end_date: date,
    planned_hours: float,
) -> dict:
    occurrences = (
        db.query(AttendanceOccurrence)
        .filter(
            AttendanceOccurrence.employee_id == employee_id,
            AttendanceOccurrence.occurrence_date >= start_date,
            AttendanceOccurrence.occurrence_date <= end_date,
        )
        .all()
    )
    result = totals(occurrences)
    return {
        "employee_id": employee_id,
        "pillar": "P1",
        "name": "Presença e Disciplina",
        "start_date": start_date,
        "end_date": end_date,
        "planned_hours": round(planned_hours, 2),
        **result,
        "absenteeism_percentage": absenteeism(result["absence_hours"], planned_hours),
    }


def month_summary(db: Session, user: dict, month: str) -> list[dict]:
    """Uma linha por pessoa ativa que a pessoa logada pode ver."""
    start, end = month_range(month)
    visible = visible_employee_ids(db, user)
    people = db.query(Employee).filter(Employee.is_active.is_(True))
    if visible is not None:
        people = people.filter(Employee.id.in_(visible))
    people = people.order_by(Employee.full_name).all()

    by_person: dict[str, list[AttendanceOccurrence]] = {}
    for occurrence in (
        db.query(AttendanceOccurrence)
        .filter(
            AttendanceOccurrence.employee_id.in_([p.id for p in people]),
            AttendanceOccurrence.occurrence_date >= start,
            AttendanceOccurrence.occurrence_date <= end,
        )
    ):
        by_person.setdefault(occurrence.employee_id, []).append(occurrence)

    rows = []
    for person in people:
        result = totals(by_person.get(person.id, []))
        rows.append({
            "employee_id": person.id,
            "employee_name": person.full_name,
            "area_name": person.area.name if person.area else None,
            "planned_hours": person.monthly_working_hours,
            **result,
            "absenteeism_percentage": absenteeism(
                result["absence_hours"], person.monthly_working_hours
            ),
        })
    return rows


def count_unjustified_absences(
    db: Session,
    employee_id: str,
    start_date: date,
    end_date: date,
) -> int:
    return (
        db.query(AttendanceOccurrence)
        .filter(
            AttendanceOccurrence.employee_id == employee_id,
            AttendanceOccurrence.occurrence_date >= start_date,
            AttendanceOccurrence.occurrence_date <= end_date,
            AttendanceOccurrence.occurrence_type == "absence",
            AttendanceOccurrence.is_justified.is_(False),
        )
        .count()
    )

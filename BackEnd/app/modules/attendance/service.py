from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.attendance.models import AttendanceOccurrence
from app.modules.people.organization import team_ids
from app.modules.permissions.service import effective_permissions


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

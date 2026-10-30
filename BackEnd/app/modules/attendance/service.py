from datetime import date

from sqlalchemy.orm import Session

from app.modules.attendance.models import AttendanceOccurrence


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

    absences = [
        occurrence
        for occurrence in occurrences
        if occurrence.occurrence_type == "absence"
    ]

    absence_hours = sum(
        occurrence.duration_hours for occurrence in absences
    )

    justified_hours = sum(
        occurrence.duration_hours
        for occurrence in absences
        if occurrence.is_justified
    )

    unjustified_hours = sum(
        occurrence.duration_hours
        for occurrence in absences
        if not occurrence.is_justified
    )

    lateness_hours = sum(
        occurrence.duration_hours
        for occurrence in occurrences
        if occurrence.occurrence_type == "lateness"
    )

    percentage = round((absence_hours / planned_hours) * 100, 2)

    return {
        "employee_id": employee_id,
        "pillar": "P1",
        "name": "Presença e Disciplina",
        "start_date": start_date,
        "end_date": end_date,
        "planned_hours": round(planned_hours, 2),
        "absence_hours": round(absence_hours, 2),
        "justified_absence_hours": round(justified_hours, 2),
        "unjustified_absence_hours": round(unjustified_hours, 2),
        "lateness_hours": round(lateness_hours, 2),
        "absenteeism_percentage": percentage,
        "occurrences_count": len(occurrences),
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

import calendar
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.modules.attendance import service
from app.modules.attendance.models import AttendanceOccurrence
from app.modules.attendance.schemas import (
    AttendanceOccurrenceCreate,
    AttendanceOccurrenceResponse,
    AttendanceOccurrenceUpdate,
    AttendanceSummaryRow,
)
from app.modules.people.models import Employee
from app.modules.permissions.dependencies import require_permission
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/attendance", tags=["Presença e Disciplina"])


def get_employee(db: Session, employee_id: str) -> Employee:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Colaborador não encontrado.")
    return employee


@router.post("/", response_model=AttendanceOccurrenceResponse)
def create_occurrence(
    payload: AttendanceOccurrenceCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("attendance.create")),
):
    service.ensure_hr_role(current_user)
    service.ensure_not_self(current_user, payload.employee_id)
    get_employee(db, payload.employee_id)
    occurrence = AttendanceOccurrence(
        **payload.model_dump(), registered_by_id=current_user["user_id"]
    )
    db.add(occurrence)
    db.commit()
    db.refresh(occurrence)
    return service.to_response(occurrence)


@router.get("/summary", response_model=list[AttendanceSummaryRow])
def month_summary(
    month: str = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", description="Mês no formato AAAA-MM"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Uma linha por pessoa que você pode ver: você, sua equipe ou todos."""
    return service.month_summary(db, current_user, month)


@router.put("/{occurrence_id}", response_model=AttendanceOccurrenceResponse)
def update_occurrence(
    occurrence_id: str,
    payload: AttendanceOccurrenceUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("attendance.update")),
):
    service.ensure_hr_role(current_user)
    occurrence = service.get_occurrence(db, occurrence_id)
    service.ensure_not_self(current_user, occurrence.employee_id)
    for field, value in payload.model_dump().items():
        setattr(occurrence, field, value)
    db.commit()
    db.refresh(occurrence)
    return service.to_response(occurrence)


@router.delete("/{occurrence_id}", status_code=204)
def delete_occurrence(
    occurrence_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("attendance.delete")),
):
    service.ensure_hr_role(current_user)
    occurrence = service.get_occurrence(db, occurrence_id)
    service.ensure_not_self(current_user, occurrence.employee_id)
    db.delete(occurrence)
    db.commit()
    return Response(status_code=204)


@router.get("/employee/{employee_id}", response_model=list[AttendanceOccurrenceResponse])
def list_occurrences(
    employee_id: str,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service.ensure_can_view(db, current_user, employee_id)

    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    query = db.query(AttendanceOccurrence).filter(
        AttendanceOccurrence.employee_id == employee_id
    )
    if start_date:
        query = query.filter(AttendanceOccurrence.occurrence_date >= start_date)
    if end_date:
        query = query.filter(AttendanceOccurrence.occurrence_date <= end_date)

    return [
        service.to_response(occurrence)
        for occurrence in query.order_by(
            AttendanceOccurrence.occurrence_date.desc(),
            AttendanceOccurrence.created_at.desc(),
        )
    ]


@router.get("/p1/{employee_id}")
def get_employee_p1(
    employee_id: str,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service.ensure_can_view(db, current_user, employee_id)
    employee = get_employee(db, employee_id)

    if start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    last_day = calendar.monthrange(start_date.year, start_date.month)[1]
    expected_start = date(start_date.year, start_date.month, 1)
    expected_end = date(start_date.year, start_date.month, last_day)

    if start_date != expected_start or end_date != expected_end:
        raise HTTPException(
            status_code=422,
            detail="O cálculo do P1 deve considerar um mês completo.",
        )

    monthly_hours = employee.monthly_working_hours

    if monthly_hours is None or monthly_hours <= 0:
        raise HTTPException(
            status_code=422,
            detail="Cadastre uma carga horária mensal válida para este colaborador.",
        )

    return service.calculate_p1(
        db=db,
        employee_id=employee_id,
        start_date=start_date,
        end_date=end_date,
        planned_hours=monthly_hours,
    )

import calendar
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.modules.attendance.models import AttendanceOccurrence
from app.modules.attendance.schemas import (
    AttendanceOccurrenceCreate,
    AttendanceOccurrenceResponse,
)
from app.modules.attendance.service import calculate_p1
from app.modules.people.models import Employee
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/attendance", tags=["Presença e Disciplina"])


def can_access_employee(current_user: dict, employee_id: str) -> bool:
    role = str(current_user.get("role", "")).lower()
    return (
        current_user.get("user_id") == employee_id
        or role in {"admin", "hr", "rh"}
    )


@router.post("/", response_model=AttendanceOccurrenceResponse)
def create_occurrence(
    payload: AttendanceOccurrenceCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not can_access_employee(current_user, payload.employee_id):
        raise HTTPException(
            status_code=403,
            detail="Você não tem permissão para registrar ocorrências para este colaborador.",
        )

    employee = (
        db.query(Employee)
        .filter(Employee.id == payload.employee_id)
        .first()
    )
    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Colaborador não encontrado.",
        )

    occurrence = AttendanceOccurrence(**payload.model_dump())
    db.add(occurrence)
    db.commit()
    db.refresh(occurrence)
    return occurrence


@router.get("/employee/{employee_id}", response_model=list[AttendanceOccurrenceResponse])
def list_occurrences(
    employee_id: str,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not can_access_employee(current_user, employee_id):
        raise HTTPException(
            status_code=403,
            detail="Você não tem permissão para consultar estas ocorrências.",
        )

    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    query = db.query(AttendanceOccurrence).filter(
        AttendanceOccurrence.employee_id == employee_id
    )

    if start_date:
        query = query.filter(
            AttendanceOccurrence.occurrence_date >= start_date
        )
    if end_date:
        query = query.filter(
            AttendanceOccurrence.occurrence_date <= end_date
        )

    return query.order_by(
        AttendanceOccurrence.occurrence_date.desc()
    ).all()



@router.get("/p1/{employee_id}")
def get_employee_p1(
    employee_id: str,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not can_access_employee(current_user, employee_id):
        raise HTTPException(
            status_code=403,
            detail="Você não tem permissão para consultar o P1 deste colaborador.",
        )

    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Colaborador não encontrado.",
        )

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

    return calculate_p1(
        db=db,
        employee_id=employee_id,
        start_date=start_date,
        end_date=end_date,
        planned_hours=monthly_hours,
    )

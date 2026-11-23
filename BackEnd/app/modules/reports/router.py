import csv
import io

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.modules.assessment.assessment_360.models import Assessment360
from app.modules.assessment.assessment_360.service import (
    consolidate_perspectives,
    stored_feedbacks,
)
from app.modules.goals.models import Goal
from app.modules.goals.progress import visible_owner_ids
from app.modules.people.models import Employee
from app.modules.people.organization import org_chart
from app.modules.permissions.dependencies import require_permission
from app.modules.permissions.service import has_permission
from app.shared.db import get_db

router = APIRouter(prefix="/reports", tags=["Relatórios"])


def csv_response(filename: str, headers: list[str], rows: list[list[object]]) -> Response:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        safe_row = []
        for value in row:
            if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
                value = "'" + value
            safe_row.append(value)
        writer.writerow(safe_row)
    return Response(
        content="\ufeff" + output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/goals.csv")
def export_goals(
    area_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("goals.export")),
):
    query = db.query(Goal, Employee).join(Employee, Employee.id == Goal.employee_id)
    owners = visible_owner_ids(db, current_user)
    if owners is not None:
        query = query.filter(Goal.employee_id.in_(owners))
    if area_id:
        query = query.filter(Employee.area_id == area_id)
    rows = [
        [
            employee.full_name,
            employee.area.name if employee.area else "",
            goal.title,
            goal.status,
            goal.current_value,
            goal.target_value,
            goal.unit or "",
            goal.start_date.isoformat() if goal.start_date else "",
            goal.due_date.isoformat() if goal.due_date else "",
        ]
        for goal, employee in query.order_by(Goal.created_at.desc()).all()
    ]
    return csv_response(
        "metas.csv",
        ["Colaborador", "Área", "Meta", "Situação", "Progresso", "Alvo", "Unidade", "Início", "Prazo"],
        rows,
    )


@router.get("/assessments.csv")
def export_assessments(
    area_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("assessments.export")),
):
    if not has_permission(db, current_user, "assessments.view"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Permissão para ver todos os resultados necessária.")
    query = db.query(Assessment360, Employee).join(
        Employee, Employee.id == Assessment360.employee_id
    )
    if area_id:
        query = query.filter(Employee.area_id == area_id)
    rows = []
    for assessment, employee in query.order_by(Assessment360.created_at.desc()).all():
        perspectives = consolidate_perspectives(stored_feedbacks(assessment))
        score = assessment.score
        if assessment.status != "completed" or any(
            item.average_score is None for item in perspectives
        ):
            score = ""
        rows.append([
            employee.full_name,
            employee.area.name if employee.area else "",
            assessment.status,
            assessment.created_at.isoformat(),
            score,
        ])
    return csv_response(
        "avaliacoes-360.csv",
        ["Colaborador", "Área", "Situação", "Criada em", "Nota final"],
        rows,
    )


@router.get("/organization.csv")
def export_organization(
    area_id: str | None = None,
    db: Session = Depends(get_db),
    _current_user: dict = Depends(require_permission("employees.export")),
):
    employees = org_chart(db)
    if area_id:
        employees = [employee for employee in employees if employee.area_id == area_id]
    names = {employee.id: employee.full_name for employee in org_chart(db)}
    rows = [
        [
            employee.full_name,
            employee.position or "",
            employee.area.name if employee.area else "",
            names.get(employee.manager_id, ""),
        ]
        for employee in employees
    ]
    return csv_response(
        "organograma.csv",
        ["Colaborador", "Cargo", "Área", "Gestor"],
        rows,
    )

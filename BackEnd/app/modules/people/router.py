from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.modules.audit import record_audit, snapshot
from app.modules.people import organization
from app.modules.people.models import Employee
from app.modules.people.schemas import (
    EmployeeCreate,
    EmployeeDetail,
    EmployeeResponse,
    EmployeeSummary,
    EmployeeUpdate,
    OrganizationUpdate,
    OrgChartNode,
)
from app.modules.permissions.dependencies import require_permission
from app.modules.permissions.service import effective_permissions
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/people", tags=["Pessoas / Colaboradores"])

# Quem tem uma destas permissões precisa escolher pessoas em listas.
FULL_LIST_PERMISSIONS = {
    "employees.view",
    "goals.create",
    "assessments.create",
    "potential.create",
    "permissions.update",
}


@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("employees.create")),
):
    if db.query(Employee).filter(Employee.email == payload.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe um colaborador cadastrado com este e-mail."
        )
    if db.query(Employee).filter(Employee.cpf == payload.cpf).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe um colaborador cadastrado com este CPF."
        )

    organization.ensure_area_exists(db, payload.area_id)
    organization.ensure_valid_manager(db, None, payload.manager_id)
    employee = Employee(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        cpf=payload.cpf,
        phone=payload.phone,
        department=payload.department,
        position=payload.position,
        birth_date=payload.birth_date,
        admission_date=payload.admission_date,
        monthly_working_hours=payload.monthly_working_hours,
        area_id=payload.area_id,
        manager_id=payload.manager_id,
        role="employee",
        is_active=True,
    )
    db.add(employee)
    try:
        db.flush()
        record_audit(
            db, "employee.created", "employee", employee.id, None, snapshot(employee),
            actor_id=current_user["user_id"],
        )
        organization.record_snapshot(db, employee)
        db.commit()
        db.refresh(employee)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe um colaborador com este e-mail ou CPF.",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível salvar o colaborador.",
        ) from exc
    return employee

@router.get("/", response_model=list[EmployeeSummary])
async def list_employees(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = db.query(Employee)
    if not FULL_LIST_PERMISSIONS & effective_permissions(db, current_user):
        query = query.filter(Employee.id == current_user["user_id"])
    return query.order_by(Employee.created_at.desc()).all()


# Todos os logados veem o organograma, mas só com nome, cargo e área.
@router.get("/org-chart", response_model=list[OrgChartNode])
async def get_org_chart(
    as_of: date | None = None,
    db: Session = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    return organization.org_chart(db, as_of)


@router.patch("/{employee_id}/organization", response_model=OrgChartNode)
async def update_organization(
    employee_id: str,
    payload: OrganizationUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_permission("employees.update")),
):
    return organization.update_organization(
        db, employee_id, payload.model_dump(exclude_unset=True)
    )



def get_employee_or_404(db: Session, employee_id: str) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Colaborador não encontrado.")
    return employee


@router.get("/{employee_id}", response_model=EmployeeDetail)
async def get_employee(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Dados de um colaborador. O CPF só vem para a própria pessoa ou quem pode alterar."""
    employee = get_employee_or_404(db, employee_id)
    allowed = effective_permissions(db, current_user)
    is_self = current_user["user_id"] == employee_id
    if not is_self and not {"employees.view", "employees.update"} & allowed:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Você não pode consultar este colaborador.")
    detail = EmployeeDetail.model_validate(employee)
    if not is_self and "employees.update" not in allowed:
        detail.cpf = None
    return detail


@router.patch("/{employee_id}", response_model=EmployeeDetail)
async def update_employee(
    employee_id: str,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_permission("employees.update")),
):
    """Corrige os dados cadastrais. Senha e papel não mudam por aqui."""
    employee = get_employee_or_404(db, employee_id)
    before = snapshot(employee)
    changes = payload.model_dump(exclude_unset=True)
    for field in ("full_name", "email", "cpf"):
        if field in changes and changes[field] is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Este campo é obrigatório.")
    for field, label in (("email", "e-mail"), ("cpf", "CPF")):
        if field in changes and db.query(Employee).filter(
            getattr(Employee, field) == changes[field], Employee.id != employee_id
        ).first():
            raise HTTPException(
                status.HTTP_409_CONFLICT, f"Já existe outro colaborador com este {label}."
            )
    for field, value in changes.items():
        setattr(employee, field, value.strip() if isinstance(value, str) else value)
    after = snapshot(employee)
    if before != after:
        record_audit(
            db, "employee.updated", "employee", employee.id, before, after,
        )
    db.commit()
    db.refresh(employee)
    return employee


def set_active(db: Session, user: dict, employee_id: str, active: bool) -> Employee:
    employee = get_employee_or_404(db, employee_id)
    if not active and employee_id == user["user_id"]:
        raise HTTPException(status.HTTP_409_CONFLICT, "Você não pode desativar a si mesmo.")
    if employee.is_active != active:
        before = {"is_active": employee.is_active}
        employee.is_active = active
        organization.record_snapshot(db, employee)
        record_audit(
            db, "employee.activated" if active else "employee.deactivated",
            "employee", employee.id, before, {"is_active": active},
        )
    db.commit()
    db.refresh(employee)
    return employee


@router.post("/{employee_id}/deactivate", response_model=EmployeeDetail)
async def deactivate_employee(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("employees.delete")),
):
    """A pessoa não entra mais e sai do organograma e do 9-Box; os dados ficam."""
    return set_active(db, current_user, employee_id, False)


@router.post("/{employee_id}/activate", response_model=EmployeeDetail)
async def activate_employee(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("employees.delete")),
):
    return set_active(db, current_user, employee_id, True)

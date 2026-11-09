from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.modules.permissions.dependencies import require_permission
from app.modules.procedures import service, workflow
from app.modules.procedures.schemas import (
    ProcedureCreate,
    ProcedureDecision,
    ProcedureRejection,
    ProcedureResponse,
    ProcedureStatus,
    ProcedureUpdate,
)
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/procedures", tags=["Procedimentos internos"])


@router.get("/", response_model=list[ProcedureResponse])
def list_procedures(
    q: str | None = None,
    area_id: str | None = None,
    status_filter: ProcedureStatus | None = Query(None, alias="status"),
    category_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return [
        service.to_response(db, procedure)
        for procedure in service.list_procedures(db, current_user, q, area_id, status_filter, category_id)
    ]


@router.get("/approvals", response_model=list[ProcedureResponse])
def list_awaiting_my_review(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """O que espera a aprovação de quem está logado."""
    return [service.to_response(db, p) for p in service.awaiting_review(db, current_user)]


@router.get("/{procedure_id}", response_model=ProcedureResponse)
def get_procedure(
    procedure_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return service.to_response(db, service.get_visible_or_404(db, current_user, procedure_id))


@router.post("/", response_model=ProcedureResponse, status_code=status.HTTP_201_CREATED)
def create_procedure(
    payload: ProcedureCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("procedures.create")),
):
    return service.to_response(db, service.create_procedure(db, current_user, payload))


@router.patch("/{procedure_id}", response_model=ProcedureResponse)
def update_procedure(
    procedure_id: str,
    payload: ProcedureUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("procedures.update")),
):
    return service.to_response(
        db, service.update_procedure(db, current_user, procedure_id, payload)
    )


@router.delete("/{procedure_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_procedure(
    procedure_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service.delete_procedure(db, current_user, procedure_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{procedure_id}/submit", response_model=ProcedureResponse)
def submit_procedure(
    procedure_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Envia para o gestor; sem ninguém acima do autor, já publica."""
    procedure = service.get_visible_or_404(db, current_user, procedure_id)
    hr = service.is_hr(db, current_user)
    return service.to_response(db, workflow.submit(db, current_user, procedure, hr))


@router.post("/{procedure_id}/approve", response_model=ProcedureResponse)
def approve_procedure(
    procedure_id: str,
    payload: ProcedureDecision,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Gestor aprova e passa para o gerente; o gerente aprova e publica."""
    procedure = service.get_visible_or_404(db, current_user, procedure_id)
    hr = service.is_hr(db, current_user)
    return service.to_response(
        db, workflow.decide(db, current_user, procedure, hr, True, payload.comment)
    )


@router.post("/{procedure_id}/reject", response_model=ProcedureResponse)
def reject_procedure(
    procedure_id: str,
    payload: ProcedureRejection,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Devolve ao autor com o motivo."""
    procedure = service.get_visible_or_404(db, current_user, procedure_id)
    hr = service.is_hr(db, current_user)
    return service.to_response(
        db, workflow.decide(db, current_user, procedure, hr, False, payload.comment)
    )

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.modules.audit import AuditLog
from app.modules.permissions import service
from app.modules.permissions.catalog import ACTIONS, MODULES, PERMISSIONS
from app.modules.permissions.dependencies import require_permission
from app.modules.permissions.schemas import (
    GroupCreate,
    GroupPermissionsUpdate,
    GroupResponse,
    GroupUpdate,
    PermissionAction,
    PermissionModuleInfo,
)
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/permissions", tags=["Permissões"])
can_view = require_permission("permissions.view")
can_create = require_permission("permissions.create")
can_update = require_permission("permissions.update")
can_delete = require_permission("permissions.delete")


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_id: str
    action: str
    entity_type: str
    entity_id: str
    before: dict | None
    after: dict | None
    created_at: datetime


@router.get("/", response_model=list[PermissionModuleInfo])
def list_permissions(_user: dict = Depends(get_current_user)):
    return [
        PermissionModuleInfo(
            key=module.key,
            name=module.name,
            actions=[
                PermissionAction(
                    key=f"{module.key}.{action}", action=action, description=description
                )
                for action in ACTIONS
                if (description := module.actions.get(action))
            ],
        )
        for module in MODULES
    ]


@router.get("/me", response_model=list[str])
def my_permissions(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return sorted(service.effective_permissions(db, current_user))


@router.get("/groups", response_model=list[GroupResponse])
def list_groups(db: Session = Depends(get_db), _user: dict = Depends(can_view)):
    return [service.to_response(db, group) for group in service.list_groups(db)]


@router.get("/audit", response_model=list[AuditLogResponse])
def list_audit_logs(
    entity_type: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user: dict = Depends(can_view),
):
    query = db.query(AuditLog)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    return query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()


@router.post("/groups", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    db: Session = Depends(get_db),
    _user: dict = Depends(can_create),
):
    return service.to_response(db, service.create_group(db, payload))


@router.get("/groups/{group_id}", response_model=GroupResponse)
def get_group(group_id: str, db: Session = Depends(get_db), _user: dict = Depends(can_view)):
    return service.to_response(db, service.get_group_or_404(db, group_id))


@router.patch("/groups/{group_id}", response_model=GroupResponse)
def update_group(
    group_id: str,
    payload: GroupUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(can_update),
):
    return service.to_response(db, service.update_group(db, group_id, payload))


@router.delete("/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(group_id: str, db: Session = Depends(get_db), _user: dict = Depends(can_delete)):
    service.delete_group(db, group_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def known_permission(key: str) -> str:
    if key not in PERMISSIONS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Permissão não encontrada.")
    return key


@router.put("/groups/{group_id}/permissions", response_model=GroupResponse)
def replace_group_permissions(
    group_id: str,
    payload: GroupPermissionsUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(can_update),
):
    group = service.set_permissions(db, group_id, payload.permissions)
    return service.to_response(db, group)


@router.post("/groups/{group_id}/permissions/{key}", response_model=GroupResponse)
def add_group_permission(
    group_id: str,
    key: str = Depends(known_permission),
    db: Session = Depends(get_db),
    _user: dict = Depends(can_update),
):
    return service.to_response(db, service.add_permission(db, group_id, key))


@router.delete("/groups/{group_id}/permissions/{key}", response_model=GroupResponse)
def remove_group_permission(
    group_id: str,
    key: str = Depends(known_permission),
    db: Session = Depends(get_db),
    _user: dict = Depends(can_update),
):
    return service.to_response(db, service.remove_permission(db, group_id, key))


@router.post("/groups/{group_id}/members/{employee_id}", response_model=GroupResponse)
def add_group_member(
    group_id: str,
    employee_id: str,
    db: Session = Depends(get_db),
    _user: dict = Depends(can_update),
):
    return service.to_response(db, service.add_member(db, group_id, employee_id))


@router.delete("/groups/{group_id}/members/{employee_id}", response_model=GroupResponse)
def remove_group_member(
    group_id: str,
    employee_id: str,
    db: Session = Depends(get_db),
    _user: dict = Depends(can_update),
):
    return service.to_response(db, service.remove_member(db, group_id, employee_id))

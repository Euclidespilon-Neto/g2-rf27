from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.modules.permissions import service
from app.modules.permissions.catalog import PERMISSIONS
from app.modules.permissions.dependencies import require_permission
from app.modules.permissions.schemas import (
    GroupCreate,
    GroupResponse,
    GroupUpdate,
    PermissionInfo,
)
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/permissions", tags=["Permissões"])
can_manage = require_permission("manage_permissions")


@router.get("/", response_model=list[PermissionInfo])
def list_permissions(_user: dict = Depends(get_current_user)):
    return [PermissionInfo(key=k, description=d) for k, d in PERMISSIONS.items()]


@router.get("/groups", response_model=list[GroupResponse])
def list_groups(db: Session = Depends(get_db), _user: dict = Depends(can_manage)):
    return [service.to_response(db, group) for group in service.list_groups(db)]


@router.post("/groups", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    db: Session = Depends(get_db),
    _user: dict = Depends(can_manage),
):
    return service.to_response(db, service.create_group(db, payload))


@router.get("/groups/{group_id}", response_model=GroupResponse)
def get_group(group_id: str, db: Session = Depends(get_db), _user: dict = Depends(can_manage)):
    return service.to_response(db, service.get_group_or_404(db, group_id))


@router.patch("/groups/{group_id}", response_model=GroupResponse)
def update_group(
    group_id: str,
    payload: GroupUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(can_manage),
):
    return service.to_response(db, service.update_group(db, group_id, payload))


@router.delete("/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(group_id: str, db: Session = Depends(get_db), _user: dict = Depends(can_manage)):
    service.delete_group(db, group_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

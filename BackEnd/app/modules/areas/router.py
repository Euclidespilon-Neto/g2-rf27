from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.modules.areas import service
from app.modules.areas.schemas import AreaCreate, AreaResponse, AreaUpdate
from app.modules.permissions.dependencies import require_permission
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/areas", tags=["Áreas"])
can_create = require_permission("areas.create")
can_update = require_permission("areas.update")
can_delete = require_permission("areas.delete")


# Qualquer pessoa logada vê as áreas, porque elas aparecem nos cadastros.
@router.get("/", response_model=list[AreaResponse])
def list_areas(db: Session = Depends(get_db), _user: dict = Depends(get_current_user)):
    return [service.to_response(db, area) for area in service.list_areas(db)]


@router.post("/", response_model=AreaResponse, status_code=status.HTTP_201_CREATED)
def create_area(
    payload: AreaCreate, db: Session = Depends(get_db), _user: dict = Depends(can_create)
):
    return service.to_response(db, service.create_area(db, payload))


@router.get("/{area_id}", response_model=AreaResponse)
def get_area(area_id: str, db: Session = Depends(get_db), _user: dict = Depends(get_current_user)):
    return service.to_response(db, service.get_area_or_404(db, area_id))


@router.patch("/{area_id}", response_model=AreaResponse)
def update_area(
    area_id: str,
    payload: AreaUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(can_update),
):
    return service.to_response(db, service.update_area(db, area_id, payload))


@router.delete("/{area_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_area(area_id: str, db: Session = Depends(get_db), _user: dict = Depends(can_delete)):
    service.delete_area(db, area_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{area_id}/members/{employee_id}", response_model=AreaResponse)
def add_member(
    area_id: str, employee_id: str, db: Session = Depends(get_db), _user: dict = Depends(can_update)
):
    return service.to_response(db, service.add_member(db, area_id, employee_id))


@router.delete("/{area_id}/members/{employee_id}", response_model=AreaResponse)
def remove_member(
    area_id: str, employee_id: str, db: Session = Depends(get_db), _user: dict = Depends(can_update)
):
    return service.to_response(db, service.remove_member(db, area_id, employee_id))

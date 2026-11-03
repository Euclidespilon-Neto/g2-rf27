from dataclasses import asdict

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.modules.routines.service import routines_for
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/routines", tags=["Rotinas"])


class RoutineResponse(BaseModel):
    key: str
    name: str
    description: str
    href: str
    group: str


class RoutineListResponse(BaseModel):
    total: int
    routines: list[RoutineResponse]


@router.get("/", response_model=RoutineListResponse)
def list_routines(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    routines = [RoutineResponse(**asdict(r)) for r in routines_for(db, current_user)]
    return RoutineListResponse(total=len(routines), routines=routines)

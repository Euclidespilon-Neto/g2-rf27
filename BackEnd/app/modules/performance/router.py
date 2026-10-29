
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.modules.people.models import Employee
from app.modules.performance.service import calculate_p2
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/performance", tags=["Desempenho"])


@router.get("/p2/{employee_id}")
def get_employee_p2(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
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

    role = str(current_user.get("role", "")).lower()

    # Colaboradores só podem consultar o próprio P2.
    # RH e administradores podem consultar outros colaboradores.
    if (
        current_user["user_id"] != employee_id
        and role not in {"admin", "hr", "rh"}
    ):
        raise HTTPException(
            status_code=403,
            detail="Você não tem permissão para consultar o P2 deste colaborador.",
        )

    return calculate_p2(db, employee_id)

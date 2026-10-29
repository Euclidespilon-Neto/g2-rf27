
from sqlalchemy.orm import Session

from app.modules.goals.models import Goal


def calculate_p2(db: Session, employee_id: str) -> dict:
    """
    Calcula o P2 (Entregas Técnicas) com base nas metas
    não canceladas de um colaborador.

    Retorna None no percentual quando não há metas elegíveis
    ou quando o total planejado é zero.
    """
    goals = (
        db.query(Goal)
        .filter(
            Goal.employee_id == employee_id,
            Goal.status != "cancelled",
        )
        .all()
    )

    planned = sum(goal.target_value for goal in goals)
    delivered = sum(goal.current_value for goal in goals)

    if not goals or planned <= 0:
        percentage = None
    else:
        percentage = round((delivered / planned) * 100, 2)

    return {
        "employee_id": employee_id,
        "pillar": "P2",
        "name": "Entregas Técnicas",
        "planned": round(planned, 2),
        "delivered": round(delivered, 2),
        "percentage": percentage,
        "goals_count": len(goals),
    }

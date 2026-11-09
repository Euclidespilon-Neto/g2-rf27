from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.modules.assessment.assessment_360.models import Assessment360
from app.modules.attendance.service import count_unjustified_absences
from app.modules.goals.models import Goal
from app.modules.people.models import Employee
from app.modules.performance.models import PotentialAssessment

OKR_WEIGHT = 0.6
BEHAVIORAL_WEIGHT = 0.4
PENALTY_PER_ABSENCE = 5
MAX_ABSENCE_PENALTY = 20
ABSENCE_WINDOW_DAYS = 365
# Gatilho de incongruência: Estrela com menos de 6 meses de casa vai para a
# Banca de Calibração de Rampa.
RAMP_UP_DAYS = 183
MEDIUM_THRESHOLD = 50
HIGH_THRESHOLD = 75

# Chave: (faixa do desempenho no Eixo X, faixa do potencial no Eixo Y).
NINE_BOX_QUADRANTS = {
    ("low", "low"): "Insuficiente",
    ("medium", "low"): "Eficaz",
    ("high", "low"): "Especialista",
    ("low", "medium"): "Questionável",
    ("medium", "medium"): "Mantenedor",
    ("high", "medium"): "Forte Desempenho",
    ("low", "high"): "Enigma",
    ("medium", "high"): "Forte Potencial",
    ("high", "high"): "Estrela",
}


def calculate_p2(db: Session, employee_id: str) -> dict:
    """
    Calcula o P2 (Entregas Técnicas) com base nas metas
    aceitas e não canceladas de um colaborador.

    Cada meta conta no máximo 100%, para a superentrega em uma meta
    não compensar outra nem mascarar o pilar comportamental.

    Retorna None no percentual quando não há metas elegíveis
    ou quando o total planejado é zero.
    """
    goals = (
        db.query(Goal)
        .filter(
            Goal.employee_id == employee_id,
            Goal.status != "cancelled",
            # Aceite digital: meta sem aceite do colaborador ainda não vale.
            Goal.accepted_at.isnot(None),
        )
        .all()
    )

    planned = sum(goal.target_value for goal in goals)
    delivered = sum(goal.current_value for goal in goals)
    counted = sum(
        min(goal.current_value, goal.target_value)
        for goal in goals
    )

    if not goals or planned <= 0:
        percentage = None
    else:
        percentage = round((counted / planned) * 100, 2)

    return {
        "employee_id": employee_id,
        "pillar": "P2",
        "name": "Entregas Técnicas",
        "planned": round(planned, 2),
        "delivered": round(delivered, 2),
        "percentage": percentage,
        "goals_count": len(goals),
    }


def calculate_absence_penalty(unjustified_absences: int) -> int:
    return min(
        unjustified_absences * PENALTY_PER_ABSENCE,
        MAX_ABSENCE_PENALTY,
    )


def calculate_performance_x(
    okr_score: float,
    behavioral_score: float,
    absence_penalty: float,
) -> float:
    weighted = (
        okr_score * OKR_WEIGHT
        + behavioral_score * BEHAVIORAL_WEIGHT
    )
    return round(max(weighted - absence_penalty, 0.0), 2)


def calculate_potential_y(assessment: PotentialAssessment) -> float:
    """Converte a média das respostas de 1 a 5 para 0 a 100."""

    average = (
        assessment.learning_agility
        + assessment.leadership
        + assessment.ambition
    ) / 3
    return round(((average - 1) / 4) * 100, 2)


def classify_axis(value: float) -> str:
    if value >= HIGH_THRESHOLD:
        return "high"
    if value >= MEDIUM_THRESHOLD:
        return "medium"
    return "low"


def get_latest_behavioral_score(db: Session, employee_id: str) -> float | None:
    assessment = (
        db.query(Assessment360)
        .filter(
            Assessment360.employee_id == employee_id,
            Assessment360.status == "completed",
            Assessment360.score.isnot(None),
        )
        .order_by(Assessment360.updated_at.desc())
        .first()
    )
    return assessment.score if assessment else None


def get_latest_potential(
    db: Session,
    employee_id: str,
) -> PotentialAssessment | None:
    return (
        db.query(PotentialAssessment)
        .filter(PotentialAssessment.employee_id == employee_id)
        .order_by(PotentialAssessment.created_at.desc())
        .first()
    )


def calculate_nine_box(db: Session, employee_id: str) -> dict:
    """Cruza desempenho e potencial; o quadrante exige os dois eixos."""

    today = date.today()
    okr_score = calculate_p2(db, employee_id)["percentage"]
    behavioral_score = get_latest_behavioral_score(db, employee_id)
    potential = get_latest_potential(db, employee_id)
    absence_penalty = calculate_absence_penalty(
        count_unjustified_absences(
            db,
            employee_id,
            today - timedelta(days=ABSENCE_WINDOW_DAYS),
            today,
        )
    )

    missing = []
    if okr_score is None:
        missing.append("okr")
    if behavioral_score is None:
        missing.append("avaliacao_360")
    if potential is None:
        missing.append("potencial")

    performance_x = None
    if okr_score is not None and behavioral_score is not None:
        performance_x = calculate_performance_x(
            okr_score,
            behavioral_score,
            absence_penalty,
        )

    potential_y = calculate_potential_y(potential) if potential else None

    quadrant = None
    if performance_x is not None and potential_y is not None:
        quadrant = NINE_BOX_QUADRANTS[
            (classify_axis(performance_x), classify_axis(potential_y))
        ]

    employee = db.get(Employee, employee_id)
    tenure_days = (
        (today - employee.admission_date).days
        if employee is not None and employee.admission_date
        else None
    )

    return {
        "employee_id": employee_id,
        "okr_score": okr_score,
        "behavioral_score": behavioral_score,
        "absence_penalty": absence_penalty,
        "performance_x": performance_x,
        "potential_y": potential_y,
        "quadrant": quadrant,
        "missing": missing,
        "tenure_months": tenure_days // 30 if tenure_days is not None else None,
        "incongruent": is_incongruent(quadrant, tenure_days),
    }


def is_incongruent(quadrant: str | None, tenure_days: int | None) -> bool:
    return quadrant == "Estrela" and tenure_days is not None and tenure_days < RAMP_UP_DAYS

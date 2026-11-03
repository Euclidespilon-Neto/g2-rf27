from dataclasses import dataclass

from app.shared.dependencies import HR_ROLES


@dataclass(frozen=True)
class Routine:
    key: str
    name: str
    description: str
    href: str
    group: str


ROUTINES = (
    Routine("answer_assessments", "Responder avaliações 360°",
            "Responda as avaliações em que você foi convidado.",
            "/assessments", "Minhas rotinas"),
    Routine("track_goals", "Acompanhar metas",
            "Veja o progresso das suas metas e OKRs.",
            "/goals", "Minhas rotinas"),
    Routine("view_employees", "Consultar colaboradores",
            "Busque e filtre as pessoas cadastradas.",
            "/employees", "Gestão de pessoas"),
    Routine("create_employees", "Cadastrar colaborador",
            "Inclua uma nova pessoa no Culture OS.",
            "/employees/new", "Gestão de pessoas"),
    Routine("manage_assessments", "Gerenciar ciclos 360°",
            "Abra ciclos de avaliação e encerre os concluídos.",
            "/assessments", "Avaliação de desempenho"),
    Routine("view_nine_box", "Consultar o 9-Box",
            "Veja a posição de cada colaborador na matriz.",
            "/nine-box", "Avaliação de desempenho"),
    Routine("assess_potential", "Avaliar potencial",
            "Registre o questionário de potencial da liderança.",
            "/nine-box", "Avaliação de desempenho"),
)

EMPLOYEE_PERMISSIONS = frozenset({"answer_assessments", "track_goals"})
HR_PERMISSIONS = frozenset(routine.key for routine in ROUTINES)


def permissions_for(user: dict) -> frozenset[str]:
    # Até existir a página de permissões, elas saem do papel do usuário.
    role = str(user.get("role", "")).lower()
    return HR_PERMISSIONS if role in HR_ROLES else EMPLOYEE_PERMISSIONS


def routines_for(user: dict) -> list[Routine]:
    allowed = permissions_for(user)
    return [routine for routine in ROUTINES if routine.key in allowed]

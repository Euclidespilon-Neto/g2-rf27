from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.modules.permissions.service import effective_permissions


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
    Routine("manage_permissions", "Gerenciar permissões",
            "Crie grupos e defina o que cada pessoa pode fazer.",
            "/permissoes", "Administração"),
)


def routines_for(db: Session, user: dict) -> list[Routine]:
    allowed = effective_permissions(db, user)
    return [routine for routine in ROUTINES if routine.key in allowed]

from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session

from app.modules.permissions.service import effective_permissions


@dataclass(frozen=True)
class Routine:
    key: str
    name: str
    description: str
    href: str
    group: str
    # None: vale para todos, porque mexe só nos próprios dados.
    permission: Optional[str] = None


ROUTINES = (
    Routine("answer_assessments", "Responder avaliações 360°",
            "Responda as avaliações em que você foi convidado.",
            "/assessments", "Minhas rotinas", "assessments.answer"),
    Routine("track_goals", "Acompanhar metas",
            "Veja o progresso das suas metas e OKRs.",
            "/goals", "Minhas rotinas"),
    Routine("read_documents", "Consultar documentação",
            "Envie e leia os documentos da sua área.",
            "/documentos", "Minhas rotinas"),
    Routine("my_nine_box", "Meu 9-Box",
            "Veja a sua posição na matriz e a da sua equipe.",
            "/nine-box", "Minhas rotinas"),
    Routine("my_attendance", "Acompanhar presença",
            "Veja suas faltas, atrasos e o absenteísmo do mês, e os da sua equipe.",
            "/presenca", "Minhas rotinas"),
    Routine("view_org_chart", "Consultar organograma",
            "Veja a estrutura da empresa por supervisor e área.",
            "/organograma", "Minhas rotinas"),
    Routine("view_employees", "Consultar colaboradores",
            "Busque e filtre as pessoas cadastradas.",
            "/employees", "Gestão de pessoas", "employees.view"),
    Routine("create_employees", "Cadastrar colaborador",
            "Inclua uma nova pessoa no Culture OS.",
            "/employees/new", "Gestão de pessoas", "employees.create"),
    Routine("manage_areas", "Gerenciar áreas",
            "Crie as áreas da empresa e ligue cada colaborador à sua.",
            "/areas", "Gestão de pessoas", "areas.create"),
    Routine("manage_attendance", "Lançar presença",
            "Registre faltas, atrasos e atestados dos colaboradores.",
            "/presenca", "Gestão de pessoas", "attendance.create"),
    Routine("manage_goals", "Cadastrar metas",
            "Defina metas e OKRs para os colaboradores.",
            "/goals", "Gestão de pessoas", "goals.create"),
    Routine("manage_assessments", "Gerenciar ciclos 360°",
            "Abra ciclos de avaliação e encerre os concluídos.",
            "/assessments", "Avaliação de desempenho", "assessments.create"),
    Routine("manage_questions", "Cadastrar perguntas da 360°",
            "Monte as escalas e as perguntas usadas nas avaliações.",
            "/assessments", "Avaliação de desempenho", "assessment_questions.create"),
    Routine("view_nine_box", "Consultar o 9-Box da empresa",
            "Veja a posição de todos os colaboradores na matriz.",
            "/nine-box", "Avaliação de desempenho", "nine_box.view"),
    Routine("assess_potential", "Avaliar potencial",
            "Registre o questionário de potencial da liderança.",
            "/nine-box", "Avaliação de desempenho", "potential.create"),
    Routine("upload_documents", "Enviar documentação",
            "Envie documentos por área para a base de conhecimento.",
            "/documentos", "Administração", "documents.create"),
    Routine("manage_permissions", "Gerenciar permissões",
            "Crie grupos e defina o que cada pessoa pode fazer.",
            "/permissoes", "Administração", "permissions.view"),
)


def routines_for(db: Session, user: dict) -> list[Routine]:
    allowed = effective_permissions(db, user)
    return [
        routine for routine in ROUTINES
        if routine.permission is None or routine.permission in allowed
    ]

"""Seed de demonstração do Culture OS.

Cria uma empresa fictícia completa para validar o sistema: áreas,
colaboradores com supervisor, grupos de permissão, metas, ocorrências de
presença, Avaliações 360° respondidas, potencial e documentação com
embeddings. Tudo passa pela própria API, então as regras e os cálculos
são os mesmos do uso real.

Uso, com o backend rodando:

    docker compose exec backend python -m app.scripts.seed
    docker compose exec backend python -m app.scripts.seed --reset

A senha das pessoas do seed vem de --password ou SEED_PASSWORD. Sem
nenhuma das duas, o script gera uma e mostra no final. Todos os nomes,
e-mails e CPFs são fictícios.
"""

import argparse
import os
import random
import secrets
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import or_
from sqlalchemy.orm import Session

DOMAIN = "exemplo.cultureos.com"
API = "/api/v1"
LEADERSHIP_GROUP = "Liderança (seed)"
HR_GROUP = "Analistas de RH (seed)"


@dataclass(frozen=True)
class Person:
    key: str
    name: str
    position: str
    area: str
    manager: str | None
    # Perfil usado para gerar as notas: desempenho e potencial de 1 a 5.
    performance: float
    potential: float
    role: str = "employee"

    @property
    def email(self) -> str:
        return f"{self.key}@{DOMAIN}"


AREAS = {
    "Diretoria": "Direção geral da empresa.",
    "Pessoas e Cultura": "Recrutamento, desenvolvimento e clima.",
    "Tecnologia": "Produto, engenharia e qualidade.",
    "Comercial": "Vendas e relacionamento com clientes.",
    "Financeiro": "Contas, orçamento e reembolsos.",
}

PEOPLE = (
    Person("rafael.monteiro", "Rafael Monteiro", "Diretor Geral", "Diretoria", None, 4.3, 4.4),
    Person("helena.prado", "Helena Prado", "Gerente de Pessoas e Cultura", "Pessoas e Cultura",
           "rafael.monteiro", 4.4, 3.9, role="hr"),
    Person("livia.castro", "Lívia Castro", "Analista de RH", "Pessoas e Cultura", "helena.prado", 3.7, 4.2, role="hr"),
    Person("otavio.reis", "Otávio Reis", "Assistente de RH", "Pessoas e Cultura", "helena.prado", 2.6, 2.4, role="hr"),
    Person("marcos.teixeira", "Marcos Teixeira", "Gerente de Tecnologia", "Tecnologia",
           "rafael.monteiro", 4.0, 3.6),
    Person("juliana.rocha", "Juliana Rocha", "Tech Lead", "Tecnologia", "marcos.teixeira", 4.6, 4.7),
    Person("pedro.alves", "Pedro Alves", "Desenvolvedor Backend", "Tecnologia", "juliana.rocha", 4.1, 3.0),
    Person("camila.nunes", "Camila Nunes", "Desenvolvedora Frontend", "Tecnologia", "juliana.rocha", 3.3, 4.5),
    Person("thiago.ramos", "Thiago Ramos", "Analista de QA", "Tecnologia", "juliana.rocha", 2.4, 3.2),
    Person("bianca.lopes", "Bianca Lopes", "Designer UX", "Tecnologia", "marcos.teixeira", 3.8, 2.6),
    Person("fernanda.ribeiro", "Fernanda Ribeiro", "Gerente Comercial", "Comercial",
           "rafael.monteiro", 3.6, 3.1),
    Person("lucas.martins", "Lucas Martins", "Executivo de Contas", "Comercial", "fernanda.ribeiro", 4.5, 3.8),
    Person("beatriz.souza", "Beatriz Souza", "Executiva de Contas", "Comercial", "fernanda.ribeiro", 3.1, 2.2),
    Person("gabriel.costa", "Gabriel Costa", "SDR", "Comercial", "fernanda.ribeiro", 2.2, 4.1),
    Person("roberto.lima", "Roberto Lima", "Gerente Financeiro", "Financeiro", "rafael.monteiro", 3.4, 2.5),
    Person("patricia.gomes", "Patrícia Gomes", "Analista Financeira", "Financeiro", "roberto.lima", 3.9, 3.4),
    Person("vinicius.prates", "Vinícius Prates", "Assistente Financeiro", "Financeiro", "roberto.lima", 2.9, 3.7),
)

# Dias de casa de cada pessoa. O Lucas é Estrela e entrou há pouco tempo, então
# dispara o gatilho de incongruência (menos de 6 meses de casa).
RECENT_HIRE = "lucas.martins"


def admission_for(index: int, key: str) -> date:
    days = 95 if key == RECENT_HIRE else 400 + (index * 173) % 2400
    return date.today() - timedelta(days=days)



# Planos de desenvolvimento montados pelo gestor depois da 360°.
DEVELOPMENT_PLANS = {
    "thiago.ramos": ("do", ["Reduzir o retrabalho nos testes"], [
        ("Qualidade", "Automatizar os testes de regressão do módulo de metas", 30, True),
        ("Comunicação", "Apresentar os bugs críticos na daily", 45, False),
    ]),
    "camila.nunes": ("plan", ["Ganhar autonomia nas entregas do front"], [
        ("Autonomia", "Liderar a entrega de uma tela do roadmap", 60, False),
        ("Colaboração", "Revisar um PR por semana de outra pessoa", 30, False),
    ]),
    "beatriz.souza": ("check", ["Aumentar a taxa de renovação"], [
        ("Negociação", "Fazer o curso interno de negociação", 20, True),
        ("Entrega", "Montar o plano de contas dos 10 maiores clientes", 40, True),
    ]),
}

# Estas pessoas ainda não aceitaram a última meta, para a tela de aceite.
PENDING_ACCEPTANCE = {"gabriel.costa", "vinicius.prates"}

# Estas avaliações ficam com o gestor sem responder, para a tela de pendências.
PENDING_MANAGER = {"gabriel.costa", "vinicius.prates"}

# Estas pessoas informam o progresso de uma meta, que fica aguardando o gestor.
PROGRESS_REQUESTS = {
    "pedro.alves": ("Incidentes resolvidos em até 24 h", "Zerei a fila de incidentes atrasados."),
    "camila.nunes": ("Cobertura de testes", "A cobertura de testes do front subiu com o novo pacote."),
    "lucas.martins": ("Reuniões qualificadas", "Fiz mais reuniões qualificadas este mês."),
}

LEADERSHIP_PERMISSIONS = [
    "assessments.answer", "assessments.view", "documents.view", "employees.view",
    "goals.create", "goals.view", "potential.create",
]
HR_PERMISSIONS = [
    "areas.create", "areas.update", "assessment_questions.create", "assessments.answer",
    "attendance.create", "attendance.delete", "attendance.update", "attendance.view",
    "assessments.create", "document_categories.create", "document_categories.update",
    "documents.create", "documents.update", "documents.view", "employees.create",
    "employees.update", "employees.view",
]

# Categorias da documentação cadastradas pelo RH e a de cada documento do seed.
DOCUMENT_CATEGORIES = ("Onboarding", "Operações", "Cultura", "RH", "TI")
CATEGORY_OF = {
    "Código de conduta": "Cultura",
    "Política de férias": "RH",
    "Guia de onboarding técnico": "Onboarding",
    "Processo comercial": "Operações",
    "Política de reembolso": "RH",
    "Checklist de deploy": "TI",
    "Guia de testes do front": "TI",
}

# Documentos enviados por colaboradores que esperam aprovação. Quem está na
# última coluna já aprovou a sua etapa: o da Camila está com o gerente.
PENDING_DOCUMENTS = (
    ("pedro.alves", "Checklist de deploy", "checklist-de-deploy.md", """# Checklist de deploy
1. Conferir se os testes do back e do front passaram.
2. Avisar o time no canal de deploy.
3. Publicar e acompanhar os logs por 15 minutos.
""", ()),
    ("camila.nunes", "Guia de testes do front", "guia-de-testes-do-front.md", """# Guia de testes do front
Os testes ficam ao lado do componente e buscam os elementos por papel e nome,
como uma pessoa usando leitor de tela faria.
""", ("juliana.rocha",)),
)

QUESTIONS = (
    ("Comunicação", "Comunica ideias e decisões com clareza."),
    ("Comunicação", "Escuta os colegas e considera outros pontos de vista."),
    ("Colaboração", "Ajuda o time a alcançar os objetivos em comum."),
    ("Colaboração", "Compartilha conhecimento com quem precisa."),
    ("Entrega", "Cumpre os prazos combinados."),
    ("Entrega", "Entrega trabalho com qualidade, sem retrabalho."),
    ("Cultura", "Age de acordo com os valores da empresa."),
    ("Desenvolvimento", "Busca aprender e aplicar novas habilidades."),
)

GOALS = {
    "Diretoria": [("Crescimento da receita anual", 20, "%"), ("Engajamento na pesquisa de clima", 80, "%")],
    "Pessoas e Cultura": [("Vagas fechadas no prazo", 12, "vagas"), ("Colaboradores com PDI", 100, "%"),
                          ("Treinamentos realizados", 8, "treinamentos")],
    "Tecnologia": [("Entregas do roadmap no trimestre", 10, "entregas"), ("Cobertura de testes", 80, "%"),
                   ("Incidentes resolvidos em até 24 h", 95, "%")],
    "Comercial": [("Receita nova no trimestre", 300000, "R$"), ("Reuniões qualificadas", 60, "reuniões"),
                  ("Renovações de contrato", 90, "%")],
    "Financeiro": [("Fechamento mensal até o 5º dia útil", 12, "fechamentos"),
                   ("Reembolsos pagos em até 7 dias", 95, "%")],
}

DOCUMENTS = (
    ("Código de conduta", "Diretoria", "codigo-de-conduta.md", """# Código de conduta
Respeito, transparência e responsabilidade guiam todas as decisões.
Conflitos de interesse devem ser informados ao gestor direto e ao RH.
Assédio e discriminação não são tolerados e podem ser denunciados no canal
de ética, que garante sigilo a quem denuncia.
"""),
    ("Política de férias", "Pessoas e Cultura", "politica-de-ferias.md", """# Política de férias
Cada colaborador tem 30 dias de férias por ano, que podem ser divididos em até
três períodos. Um deles precisa ter pelo menos 14 dias, e os outros, pelo menos
5 dias cada. O pedido é feito com 30 dias de antecedência e aprovado pelo
supervisor direto. O pagamento sai até 2 dias antes do início.
"""),
    ("Guia de onboarding técnico", "Tecnologia", "onboarding-tecnico.md", """# Onboarding técnico
Na primeira semana, a pessoa nova configura o ambiente com Docker Compose, lê o
guia de contribuição e faz o primeiro PR pequeno com um padrinho do time.
Todo PR precisa de revisão de outra pessoa e dos testes passando antes do merge.
"""),
    ("Processo comercial", "Comercial", "processo-comercial.md", """# Processo comercial
O SDR qualifica o lead em até 48 horas. A reunião de diagnóstico é feita pelo
executivo de contas, que envia a proposta em até 5 dias úteis. Descontos acima
de 15% precisam de aprovação da gerência comercial.
"""),
    ("Política de reembolso", "Financeiro", "politica-de-reembolso.md", """# Política de reembolso
Despesas de viagem e alimentação a trabalho são reembolsadas com nota fiscal.
O pedido é enviado até o dia 25 do mês e pago em até 7 dias. Despesas acima de
R$ 500 precisam de aprovação prévia do supervisor direto.
"""),
)


class SeedError(RuntimeError):
    pass


class Api:
    """Chama a API como cada pessoa, com o token dela."""

    def __init__(self, client, password: str):
        self.client = client
        self.password = password
        self.tokens: dict[str, str] = {}

    def token(self, email: str) -> str:
        if email not in self.tokens:
            response = self.client.post(
                f"{API}/auth/login/json", json={"email": email, "password": self.password}
            )
            if response.status_code != 200:
                raise SeedError(f"Login de {email} falhou: {response.text}")
            self.tokens[email] = response.json()["access_token"]
        return self.tokens[email]

    def call(self, email: str, method: str, path: str, expected=(200, 201), **kwargs):
        headers = {"Authorization": f"Bearer {self.token(email)}"}
        response = self.client.request(method, f"{API}{path}", headers=headers, **kwargs)
        if response.status_code not in expected:
            raise SeedError(f"{method} {path} como {email}: {response.status_code} {response.text}")
        return response.json() if response.content else None


def seed_ids(db: Session) -> list[str]:
    from app.modules.people.models import Employee

    return [row.id for row in db.query(Employee.id).filter(Employee.email.like(f"%@{DOMAIN}"))]


def reset(db: Session) -> int:
    """Apaga só o que o seed criou. Áreas ficam, porque podem ter outros dados."""
    from app.modules.assessment.assessment_360.models import (
        Assessment360, EvaluationAnswer, EvaluationSubmission,
    )
    from app.modules.assessment.likert_scale.models import LikertOption, LikertScale, Question
    from app.modules.attendance.models import AttendanceOccurrence
    from app.modules.documents.models import Document
    from app.modules.goals.models import Goal, GoalAcceptance, GoalProgressRequest
    from app.modules.people.models import Employee
    from app.modules.performance.models import PotentialAssessment
    from app.modules.permissions.models import PermissionGroup, PermissionGroupMember

    ids = seed_ids(db)
    if not ids:
        return 0
    assessment_ids = [a.id for a in db.query(Assessment360.id).filter(Assessment360.employee_id.in_(ids))]
    question_ids = [q.id for q in db.query(Question.id).filter(Question.created_by_id.in_(ids))]

    db.query(EvaluationAnswer).filter(or_(
        EvaluationAnswer.assessment_id.in_(assessment_ids),
        EvaluationAnswer.evaluator_id.in_(ids),
        EvaluationAnswer.question_id.in_(question_ids),
    )).delete(synchronize_session=False)
    db.query(EvaluationSubmission).filter(or_(
        EvaluationSubmission.assessment_id.in_(assessment_ids),
        EvaluationSubmission.evaluator_id.in_(ids),
    )).delete(synchronize_session=False)
    db.query(Assessment360).filter(Assessment360.id.in_(assessment_ids)).delete(synchronize_session=False)
    db.query(LikertOption).filter(LikertOption.question_id.in_(question_ids)).delete(synchronize_session=False)
    db.query(Question).filter(Question.id.in_(question_ids)).delete(synchronize_session=False)
    db.query(Question).filter(Question.updated_by_id.in_(ids)).update(
        {Question.updated_by_id: None}, synchronize_session=False
    )
    db.query(LikertScale).filter(LikertScale.created_by_id.in_(ids)).delete(synchronize_session=False)
    db.query(PotentialAssessment).filter(or_(
        PotentialAssessment.employee_id.in_(ids), PotentialAssessment.evaluator_id.in_(ids),
    )).delete(synchronize_session=False)
    goal_ids = [g.id for g in db.query(Goal.id).filter(Goal.employee_id.in_(ids))]
    db.query(GoalAcceptance).filter(GoalAcceptance.goal_id.in_(goal_ids)).delete(
        synchronize_session=False
    )
    db.query(GoalProgressRequest).filter(or_(
        GoalProgressRequest.goal_id.in_(goal_ids),
        GoalProgressRequest.requested_by_id.in_(ids),
        GoalProgressRequest.reviewer_id.in_(ids),
    )).delete(synchronize_session=False)
    db.query(Goal).filter(Goal.employee_id.in_(ids)).delete(synchronize_session=False)
    db.query(AttendanceOccurrence).filter(
        AttendanceOccurrence.employee_id.in_(ids)
    ).delete(synchronize_session=False)
    for document in db.query(Document).filter(Document.uploaded_by_id.in_(ids)):
        db.delete(document)
    db.query(PermissionGroupMember).filter(
        PermissionGroupMember.employee_id.in_(ids)
    ).delete(synchronize_session=False)
    for group in db.query(PermissionGroup).filter(PermissionGroup.name.in_([LEADERSHIP_GROUP, HR_GROUP])):
        db.delete(group)
    db.query(Employee).filter(Employee.manager_id.in_(ids)).update(
        {Employee.manager_id: None}, synchronize_session=False
    )
    db.query(Employee).filter(Employee.id.in_(ids)).delete(synchronize_session=False)
    db.commit()
    return len(ids)


def create_hr_user(db: Session, person: Person, password: str, cpf: str) -> str:
    """A primeira pessoa do RH entra direto no banco, porque a API pede alguém com acesso."""
    from app.core.security import get_password_hash
    from app.modules.people.models import Employee

    employee = Employee(
        full_name=person.name, email=person.email, hashed_password=get_password_hash(password),
        cpf=cpf, position=person.position, role=person.role, monthly_working_hours=176,
        admission_date=admission_for(1, person.key),
    )
    db.add(employee)
    db.commit()
    return employee.id


def score(rng: random.Random, base: float, bias: float = 0.0, spread: float = 0.6) -> int:
    return max(1, min(5, round(base + bias + rng.gauss(0, spread))))


def run(client, session_factory: Callable[[], Session], password: str, *,
        do_reset: bool = False, log: Callable[[str], None] = print) -> dict:
    rng = random.Random(2026)
    today = date.today()
    api = Api(client, password)
    by_key = {person.key: person for person in PEOPLE}
    hr = next(person for person in PEOPLE if person.role == "hr")

    with session_factory() as db:
        if seed_ids(db):
            if not do_reset:
                raise SeedError("O seed já foi aplicado. Rode com --reset para apagar e criar de novo.")
            log(f"Apagando o seed anterior ({reset(db)} pessoas).")
        hr_id = create_hr_user(db, hr, password, "90000000000")
    ids = {hr.key: hr_id}
    log(f"RH criado: {hr.email}")

    # Áreas: reaproveita as que já existem com o mesmo nome.
    existing = {area["name"]: area["id"] for area in api.call(hr.email, "GET", "/areas/")}
    area_ids = {}
    for name, description in AREAS.items():
        area_ids[name] = existing.get(name) or api.call(
            hr.email, "POST", "/areas/", json={"name": name, "description": description}
        )["id"]
    log(f"{len(area_ids)} áreas prontas.")

    # Colaboradores na ordem da hierarquia, para o supervisor já existir.
    for index, person in enumerate(PEOPLE, start=1):
        if person.key in ids:
            continue
        created = api.call(hr.email, "POST", "/people/", json={
            "full_name": person.name, "email": person.email, "password": password,
            "cpf": f"9{index:010d}", "position": person.position,
            "monthly_working_hours": 176, "area_id": area_ids[person.area],
            "manager_id": ids.get(person.manager),
            "birth_date": str(date(1980 + index % 18, index % 12 + 1, index % 27 + 1)),
            "admission_date": str(admission_for(index, person.key)),
        })
        ids[person.key] = created["id"]
    # O cadastro público cria colaboradores comuns; o seed identifica seus analistas de RH.
    from app.modules.people.models import Employee
    with session_factory() as db:
        for person in PEOPLE:
            if person.role == "hr" and person.key != hr.key:
                db.get(Employee, ids[person.key]).role = "hr"
        db.commit()
    api.call(hr.email, "PATCH", f"/people/{hr_id}/organization", json={
        "area_id": area_ids[hr.area], "manager_id": ids[hr.manager],
    })
    log(f"{len(ids)} colaboradores com área e supervisor.")

    reports = {key: [p.key for p in PEOPLE if p.manager == key] for key in by_key}
    leaders = [key for key, team in reports.items() if team and key != hr.key]
    for name, permissions, members in (
        (LEADERSHIP_GROUP, LEADERSHIP_PERMISSIONS, leaders),
        (HR_GROUP, HR_PERMISSIONS, ["livia.castro", "otavio.reis"]),
    ):
        group = api.call(hr.email, "POST", "/permissions/groups", json={
            "name": name, "description": "Criado pelo seed de demonstração.", "permissions": permissions,
        })
        for key in members:
            api.call(hr.email, "POST", f"/permissions/groups/{group['id']}/members/{ids[key]}")
    log("Grupos de permissão criados.")

    # Metas: o progresso acompanha o desempenho de cada pessoa.
    goal_count = accepted = 0
    open_goals: dict[tuple[str, str], dict] = {}
    for person in PEOPLE:
        area_goals = GOALS[person.area]
        for position, (title, target, unit) in enumerate(area_goals):
            ratio = max(0.15, min(1.3, person.performance / 4.4 * rng.uniform(0.75, 1.15)))
            current = round(target * ratio, 1)
            start = today - timedelta(days=rng.randint(60, 150))
            goal = api.call(hr.email, "POST", "/goals/", json={
                "employee_id": ids[person.key], "title": title, "target_value": target,
                "current_value": current, "unit": unit, "start_date": str(start),
                "due_date": str(start + timedelta(days=rng.choice([90, 120, 180]))),
                "status": "completed" if current >= target else "active",
            })
            goal_count += 1
            # Aceite digital: cada pessoa aceita as próprias metas, menos a
            # última de quem está em PENDING_ACCEPTANCE.
            if person.key in PENDING_ACCEPTANCE and position == len(area_goals) - 1:
                continue
            api.call(person.email, "POST", f"/goals/{goal['id']}/accept")
            accepted += 1
            if goal["status"] == "active":
                open_goals[(person.key, title)] = goal
    log(f"{goal_count} metas cadastradas, {accepted} aceitas e {goal_count - accepted} aguardando aceite.")

    for key, (title, note) in PROGRESS_REQUESTS.items():
        # Se a meta certa já estiver concluída, usa outra em andamento da pessoa.
        goal = open_goals.get((key, title)) or next(
            goal for (owner, _), goal in open_goals.items() if owner == key
        )
        value = round(min(goal["target_value"], goal["current_value"] + goal["target_value"] * 0.2), 1)
        api.call(by_key[key].email, "POST", f"/goals/{goal['id']}/progress-requests",
                 json={"requested_value": value, "note": note})
    log(f"{len(PROGRESS_REQUESTS)} progressos de meta aguardando o gestor.")

    # Presença: quem tem desempenho menor falta mais sem justificar. Ninguém
    # lança a própria, então a da Helena fica com a analista de RH.
    occurrences = 0
    for person in PEOPLE:
        launcher = by_key["livia.castro"].email if person.key == hr.key else hr.email
        unjustified = 3 if person.performance < 2.7 else 1 if person.performance < 3.5 else 0
        events = [("absence", 8, False)] * unjustified + [("absence", 8, True)] * rng.randint(0, 2)
        events += [("lateness", 1, rng.random() < 0.5)] * rng.randint(0, 3)
        for kind, hours, justified in events:
            api.call(launcher, "POST", "/attendance/", json={
                "employee_id": ids[person.key], "occurrence_type": kind, "duration_hours": hours,
                "occurrence_date": str(today - timedelta(days=rng.randint(5, 330))),
                "is_justified": justified,
                "notes": "Atestado médico." if justified and kind == "absence" else None,
            })
            occurrences += 1
    log(f"{occurrences} ocorrências de presença.")

    # Perguntas da 360°: cria as que faltarem e responde todas as ativas.
    titles = {q["title"] for q in api.call(hr.email, "GET", "/surveys/questions")}
    scale = api.call(hr.email, "POST", "/surveys/scales", json={"name": "Concordância (seed)"})
    for category, title in QUESTIONS:
        if title not in titles:
            api.call(hr.email, "POST", "/surveys/questions", json={
                "title": title, "category": category, "likert_scale_id": scale["id"],
            })
    questions = [q for q in api.call(hr.email, "GET", "/surveys/questions") if q["is_active"]]
    log(f"{len(questions)} perguntas na 360°.")

    bias = {"self": 0.4, "manager": 0.0, "peer": 0.1, "subordinate": 0.2}
    completed = pending = 0
    assessment_ids: dict[str, str] = {}
    for person in PEOPLE:
        participants = [(person.key, "self")]
        if person.manager:
            participants.append((person.manager, "manager"))
            peers = [key for key in reports[person.manager] if key != person.key]
            participants += [(key, "peer") for key in peers[:3]]
        participants += [(key, "subordinate") for key in reports[person.key][:4]]
        assessment = api.call(hr.email, "POST", "/assessment/360/", json={
            "employee_id": ids[person.key],
            "participants": [{"evaluator_id": ids[key], "feedback_type": kind} for key, kind in participants],
            "objectives": ["Fortalecer a comunicação com o time", "Cumprir as metas do ciclo"],
        })
        assessment_ids[person.key] = assessment["id"]
        skipped = False
        for key, kind in participants:
            if kind == "manager" and person.key in PENDING_MANAGER:
                skipped = True
                continue
            email = by_key[key].email
            for question in questions:
                api.call(email, "PUT",
                         f"/assessment/360/{assessment['id']}/questions/{question['id']}/response",
                         json={"score_value": score(rng, person.performance, bias[kind])})
            api.call(email, "POST", f"/assessment/360/{assessment['id']}/finalize")
        if skipped:
            pending += 1
        else:
            completed += 1
    log(f"Avaliações 360°: {completed} concluídas e {pending} aguardando o gestor.")

    for key, (stage, objectives, actions) in DEVELOPMENT_PLANS.items():
        person = by_key[key]
        api.call(by_key[person.manager].email, "PUT", f"/assessment/360/{assessment_ids[key]}/pdca", json={
            "current_stage": stage,
            "objectives": objectives,
            "development_actions": [
                {"competency": competency, "action": action,
                 "deadline": str(today + timedelta(days=days)), "completed": done}
                for competency, action, days, done in actions
            ],
        })
    log(f"{len(DEVELOPMENT_PLANS)} planos de desenvolvimento montados pelos gestores.")

    # Potencial: o supervisor avalia a equipe; o diretor é avaliado pelo RH.
    for person in PEOPLE:
        evaluator = by_key[person.manager].email if person.manager else hr.email
        api.call(evaluator, "POST", f"/performance/potential/{ids[person.key]}", json={
            "learning_agility": score(rng, person.potential, spread=0.5),
            "leadership": score(rng, person.potential, spread=0.5),
            "ambition": score(rng, person.potential, spread=0.5),
        })
    log(f"{len(PEOPLE)} avaliações de potencial.")

    # Reaproveita as categorias que já existem com o mesmo nome.
    category_ids = {c["name"].lower(): c["id"] for c in api.call(hr.email, "GET", "/document-categories/")}
    for category in DOCUMENT_CATEGORIES:
        if category.lower() not in category_ids:
            created = api.call(hr.email, "POST", "/document-categories/", json={"name": category})
            category_ids[category.lower()] = created["id"]
    log(f"{len(DOCUMENT_CATEGORIES)} categorias da documentação prontas.")

    def category_of(name):
        return category_ids[CATEGORY_OF[name].lower()] if name in CATEGORY_OF else ""

    for name, area, file_name, text in DOCUMENTS:
        api.call(hr.email, "POST", "/documents/",
                 data={"name": name, "area_id": area_ids[area], "category_id": category_of(name)},
                 files={"file": (file_name, text.encode(), "text/markdown")})
    log(f"{len(DOCUMENTS)} documentos enviados para a base de conhecimento.")

    for key, name, file_name, text, approvers in PENDING_DOCUMENTS:
        document = api.call(by_key[key].email, "POST", "/documents/",
                            data={"name": name, "category_id": category_of(name)},
                            files={"file": (file_name, text.encode(), "text/markdown")})
        for approver in approvers:
            api.call(by_key[approver].email, "POST", f"/documents/{document['id']}/approve", json={})
    log(f"{len(PENDING_DOCUMENTS)} documentos aguardando o gestor ou o gerente.")

    nine_box = api.call(hr.email, "GET", "/performance/nine-box")
    seeded = set(ids.values())
    quadrants = {}
    for item in nine_box:
        if item["employee_id"] in seeded and item["quadrant"]:
            quadrants[item["quadrant"]] = quadrants.get(item["quadrant"], 0) + 1
    return {"people": len(ids), "goals": goal_count, "occurrences": occurrences,
            "completed": completed, "pending": pending, "quadrants": quadrants,
            "progress_requests": len(PROGRESS_REQUESTS),
            "pending_documents": len(PENDING_DOCUMENTS),
            "incongruences": sum(1 for item in nine_box if item["employee_id"] in seeded and item.get("incongruent"))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Popula o Culture OS com uma empresa fictícia.")
    parser.add_argument("--reset", action="store_true", help="apaga o seed anterior antes de criar")
    parser.add_argument("--password", help="senha das pessoas do seed (ou SEED_PASSWORD)")
    args = parser.parse_args(argv)
    password = args.password or os.getenv("SEED_PASSWORD") or secrets.token_urlsafe(9)

    from fastapi.testclient import TestClient

    from app.main import app
    from app.shared.db import SessionLocal

    try:
        with TestClient(app) as client:
            summary = run(client, SessionLocal, password, do_reset=args.reset)
    except SeedError as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1

    print("\nSeed concluído.")
    print(f"  {summary['people']} pessoas, {summary['goals']} metas, {summary['occurrences']} ocorrências")
    print(f"  360°: {summary['completed']} concluídas, {summary['pending']} pendentes")
    print(f"  Progressos de meta aguardando o gestor: {summary['progress_requests']}")
    print(f"  Documentos aguardando aprovação: {summary['pending_documents']}")
    print(f"  Alertas de incongruência (Estrela com menos de 6 meses): {summary['incongruences']}")
    print("  9-Box: " + ", ".join(f"{name} {count}" for name, count in sorted(summary["quadrants"].items())))
    print(f"\nSenha de todas as pessoas do seed: {password}")
    print("Logins para testar:")
    for person, note in (
        (PEOPLE[1], "RH, vê e faz tudo"),
        (PEOPLE[0], "diretor, grupo Liderança"),
        (PEOPLE[5], "tech lead, avalia a equipe"),
        (PEOPLE[2], "analista de RH, cadastra pessoas"),
        (PEOPLE[13], "colaborador, 360° aguardando o gestor"),
        (PEOPLE[6], "colaborador comum"),
    ):
        print(f"  {person.email:38} {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

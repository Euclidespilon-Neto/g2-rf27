from dataclasses import dataclass

from app.shared.dependencies import HR_ROLES

# Colunas da tabela de permissões, na ordem em que aparecem.
ACTIONS = {
    "view": "Ver",
    "export": "Exportar",
    "create": "Cadastrar",
    "update": "Alterar",
    "delete": "Excluir",
    "answer": "Responder",
}


@dataclass(frozen=True)
class PermissionModule:
    key: str
    name: str
    # Ação -> descrição. Só entram as ações que fazem sentido na rotina.
    actions: dict[str, str]


# Ver as próprias metas, a documentação da própria área, a presença e o
# 9-Box próprios e os da equipe abaixo no organograma vale para todos e não
# depende destas permissões.
MODULES = (
    PermissionModule("employees", "Colaboradores", {
        "view": "Consultar colaboradores",
        "create": "Cadastrar colaboradores",
        "update": "Alterar dados, área e supervisor de colaboradores",
<<<<<<< HEAD
        "delete": "Desativar e reativar colaboradores",
=======
        "delete": "Excluir colaboradores",
        "export": "Exportar organograma",
>>>>>>> 26b2011 (FEAT: Relatórios e exportações)
    }),
    PermissionModule("areas", "Áreas da empresa", {
        "create": "Criar áreas",
        "update": "Alterar áreas e quem faz parte delas",
        "delete": "Excluir áreas",
    }),
    PermissionModule("documents", "Documentação", {
        "view": "Ver a documentação de todas as áreas",
        "create": "Enviar documentos para qualquer área",
        "update": "Aprovar documentos em qualquer etapa e publicar direto",
        "delete": "Excluir documentos de qualquer pessoa",
    }),
    PermissionModule("document_categories", "Categorias da documentação", {
        "create": "Cadastrar categorias da documentação",
        "update": "Renomear categorias da documentação",
        "delete": "Excluir categorias da documentação",
    }),
    PermissionModule("goals", "Metas e OKRs", {
        "view": "Ver as metas de todos",
        "create": "Cadastrar metas",
        "update": "Alterar metas e aprovar o progresso de qualquer pessoa",
        "delete": "Excluir metas",
        "export": "Exportar metas",
    }),
    PermissionModule("assessments", "Avaliação 360°", {
        "view": "Ver os resultados de todos",
        "export": "Exportar resultados 360° (também exige ver os resultados)",
        "create": "Abrir ciclos 360°",
        "update": "Encerrar ciclos 360°",
        "answer": "Responder as avaliações em que foi convidado",
    }),
    PermissionModule("assessment_questions", "Perguntas da 360°", {
        "create": "Cadastrar escalas e perguntas",
        "update": "Alterar perguntas",
    }),
    PermissionModule("attendance", "Presença", {
        "view": "Ver a presença de todos",
        "create": "Lançar faltas, atrasos e atestados",
        "update": "Alterar ocorrências de presença",
        "delete": "Excluir ocorrências de presença",
    }),
    PermissionModule("nine_box", "9-Box", {
        "view": "Ver o 9-Box da empresa inteira",
    }),
    PermissionModule("potential", "Avaliação de potencial", {
        "create": "Registrar o potencial da própria equipe",
    }),
    PermissionModule("permissions", "Permissões", {
        "view": "Ver grupos e permissões",
        "create": "Criar grupos",
        "update": "Alterar grupos, permissões e membros",
        "delete": "Excluir grupos",
    }),
)

PERMISSIONS = {
    f"{module.key}.{action}": description
    for module in MODULES
    for action, description in module.actions.items()
}

ALL_PERMISSIONS = frozenset(PERMISSIONS)


# Quem não está em nenhum grupo ainda pode responder às avaliações.
DEFAULT_EMPLOYEE_PERMISSIONS = frozenset({"assessments.answer"})


def default_permissions_for_role(role: str) -> frozenset[str]:
    """Vale para quem ainda não está em nenhum grupo."""
    if role.lower() in HR_ROLES:
        return ALL_PERMISSIONS
    return DEFAULT_EMPLOYEE_PERMISSIONS

from dataclasses import dataclass

from app.shared.dependencies import HR_ROLES

# Colunas da tabela de permissões, na ordem em que aparecem.
ACTIONS = {
    "view": "Ver",
    "create": "Cadastrar",
    "update": "Alterar",
    "delete": "Excluir",
}


@dataclass(frozen=True)
class PermissionModule:
    key: str
    name: str
    # Ação -> descrição. Só entram as ações que fazem sentido na rotina.
    actions: dict[str, str]


# Responder às próprias avaliações e ver as próprias metas valem para todos
# e não dependem destas permissões.
MODULES = (
    PermissionModule("employees", "Colaboradores", {
        "view": "Consultar colaboradores",
        "create": "Cadastrar colaboradores",
        "update": "Alterar dados de colaboradores",
        "delete": "Excluir colaboradores",
    }),
    PermissionModule("goals", "Metas e OKRs", {
        "view": "Ver as metas de todos",
        "create": "Cadastrar metas",
        "update": "Alterar metas e progresso",
        "delete": "Excluir metas",
    }),
    PermissionModule("assessments", "Avaliação 360°", {
        "view": "Ver os resultados de todos",
        "create": "Abrir ciclos 360°",
        "update": "Encerrar ciclos 360°",
    }),
    PermissionModule("nine_box", "9-Box", {
        "view": "Consultar a matriz 9-Box",
    }),
    PermissionModule("potential", "Avaliação de potencial", {
        "create": "Registrar o questionário de potencial",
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


def default_permissions_for_role(role: str) -> frozenset[str]:
    """Vale para quem ainda não está em nenhum grupo."""
    return ALL_PERMISSIONS if role.lower() in HR_ROLES else frozenset()

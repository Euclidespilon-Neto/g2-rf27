from app.shared.dependencies import HR_ROLES

# Chave usada no código -> descrição mostrada na página de permissões.
PERMISSIONS = {
    "answer_assessments": "Responder avaliações 360°",
    "track_goals": "Acompanhar as próprias metas",
    "create_goals": "Cadastrar metas",
    "view_employees": "Consultar colaboradores",
    "create_employees": "Cadastrar colaboradores",
    "manage_assessments": "Abrir e encerrar ciclos 360°",
    "view_nine_box": "Consultar o 9-Box",
    "assess_potential": "Avaliar potencial",
    "manage_permissions": "Gerenciar grupos e permissões",
}

ALL_PERMISSIONS = frozenset(PERMISSIONS)

# Vale para quem ainda não está em nenhum grupo.
DEFAULT_EMPLOYEE_PERMISSIONS = frozenset({"answer_assessments", "track_goals"})


def default_permissions_for_role(role: str) -> frozenset[str]:
    if role.lower() in HR_ROLES:
        return ALL_PERMISSIONS
    return DEFAULT_EMPLOYEE_PERMISSIONS

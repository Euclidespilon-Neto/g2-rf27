const PAGE_TITLES: Record<string, string> = {
  "/": "Visão geral",
  "/login": "Entrar",
  "/esqueci-senha": "Recuperar senha",
  "/redefinir-senha": "Redefinir senha",
  "/employees/new": "Cadastrar colaborador",
  "/goals": "Metas e OKRs",
  "/assessments": "Avaliação 360°",
  "/nine-box": "9-Box",
  "/rotinas": "Rotinas",
  "/permissoes": "Permissões",
  "/areas": "Áreas",
  "/documentos": "Documentação",
  "/organograma": "Organograma",
<<<<<<< HEAD
  "/presenca": "Presença",
=======
  "/relatorios": "Relatórios",
>>>>>>> 26b2011 (FEAT: Relatórios e exportações)
};

export const APP_NAME = "CultureOS";

export function pageTitle(path: string): string {
  const normalized = path.length > 1 ? path.replace(/\/+$/, "") : path;
  const title = PAGE_TITLES[normalized];
  return title ? `${title} · ${APP_NAME}` : APP_NAME;
}

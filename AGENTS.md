# AGENTS.md

Guia para pessoas e agentes de IA que vão mexer no Culture OS. Leia antes de
alterar o código. Visão geral e como rodar estão no [README](README.md).

## Stack

- **Back-end:** Python 3.12, FastAPI, SQLAlchemy 2, Pydantic 2, PostgreSQL 15
  com pgvector, fastembed (embeddings locais). Testes com `unittest` e SQLite em
  memória.
- **Front-end:** React 19, TypeScript, Vite, Vitest e Testing Library, ESLint.
- **Infra:** Docker Compose (frontend com Nginx, backend, postgres, redis,
  mailpit, intent-router e ollama).

## Comandos

```bash
# Subir sem o assistente de IA
docker compose up -d postgres redis mailpit
docker compose up -d --build --no-deps backend frontend

# Testes do back (sem banco real)
docker compose run --rm --no-deps -v "$PWD/BackEnd:/src" -v "$PWD/arquivos:/arquivos" \
  -w /src/tests -e PYTHONPATH=/src:/src/tests -e DATABASE_URL=postgresql://x:x@127.0.0.1:1/x \
  backend python -m unittest discover -s .

# Front
cd FrontEnd && npm test && npm run lint && npm run build

# Dados de demonstração
docker compose exec backend python -m app.scripts.seed --reset --password '<senha local>'
```

Antes de abrir um PR, os testes do back e do front, o `tsc`, o lint e o build
precisam passar.

## Onde fica cada coisa

| Assunto | Back-end | Front-end |
|---|---|---|
| Autenticação e recuperação de senha | `app/modules/auth` | `Login`, `PasswordRecovery` |
| Colaboradores, organograma | `app/modules/people` | `EmployeesPage`, `OrgChartPage` |
| Áreas e documentação | `app/modules/areas`, `documents` | `AreasPage`, `DocumentsPage` |
| Metas, aceite e progresso | `app/modules/goals` | `GoalsPage`, `GoalProgress` |
| Presença e P1 | `app/modules/attendance` | `AttendancePage`, `AttendanceForm` |
| Avaliação 360° e PDCA | `app/modules/assessment` | `AssessmentsPage`, `DevelopmentPlans` |
| 9-Box e potencial | `app/modules/performance` | `NineBoxPage`, `nineBox.ts` |
| Permissões e rotinas | `app/modules/permissions`, `routines` | `PermissionsPage`, `RoutinesPage` |
| Auditoria de alterações | `app/modules/audit.py` | — |
| Notificações | `app/modules/notifications` | `Topbar` |

As rotas estão explicadas em `BackEnd/back.md`. Tabelas novas e colunas novas
são criadas no `startup` de `app/main.py` (`create(checkfirst=True)` e
`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`); o projeto ainda não usa migrações.

## Permissões

Toda ação nova precisa de uma permissão do catálogo
(`app/modules/permissions/catalog.py`, chave `rotina.ação`).

```python
from app.modules.permissions.dependencies import require_permission

@router.post("/")
def create_thing(_user: dict = Depends(require_permission("goals.create"))):
    ...
```

- Regras que dependem da hierarquia (gestor vê a equipe) usam
  `team_ids(db, user_id)` de `app/modules/people/organization.py`.
- No front, use `usePermissions()` ou `getMyPermissions()` para esconder o que a
  pessoa não pode fazer. Esconder na tela não substitui o `403` na API.
- Para uma rotina nova aparecer em `/rotinas`, inclua em
  `app/modules/routines/service.py`.

## Processo

1. **Spec antes do código:** cada entrega começa com uma issue `story` no formato
   Como / quero / para que, com critérios Dado / quando / então, e tarefas `task`
   ligadas como sub-issues. Use o milestone da sprint.
2. **Um commit por tarefa:** mensagem com prefixo (`feat`, `fix`, `docs`,
   `test`, `refactor`, `chore`) e o número da tarefa, por exemplo
   `feat(goals): aceite digital da meta (#254)`.
3. **PR pequeno** (cerca de 300 linhas), com resumo, commits, como testar,
   `Closes #...`, checklist da Definition of Done e a seção "Uso de IA".
4. **Revisão de outra pessoa** antes do merge. Merge commit, sem squash, para
   manter cada commit ligado à sua tarefa.
5. Nada vai direto para a `main`.

## Regras para quem usa IA

- Código gerado por IA é rascunho: alguém do time precisa entender e conseguir
  explicar o que entra.
- O uso de IA é declarado na seção "Uso de IA" da issue e do PR. Os commits são
  autorais e não levam linha de coautoria de IA.
- Nunca cole segredos, senhas, tokens ou dados pessoais reais em prompts.
- Confira validação de entrada, autenticação, permissões e dependências novas.

## Segurança e LGPD

- Nenhum segredo no repositório: use `.env` (há um `.env.example`). Senhas de
  teste são passadas na linha de comando.
- Listas de colaboradores não trazem CPF. O CPF só aparece para a própria pessoa
  ou quem pode alterar colaboradores.
- O organograma mostra só nome, e-mail, cargo e área.
- Fluxos públicos de autenticação (`app/modules/auth`) não revelam se o e-mail
  existe, salvam e-mail digitado, origem (IP) e tokens apenas como HMAC-SHA256
  (`SECRET_KEY`) e enviam e-mails em segundo plano (Mailpit em dev). Toda troca
  de senha incrementa `Employee.auth_version` para invalidar sessões anteriores,
  e rotas administrativas nunca expõem tokens ou hashes.
- `record_audit` (`app/modules/audit.py`) exige `actor_id` autenticado; não use
  em endpoints públicos sem sessão ativa.
- Dados de exemplo são fictícios (`@exemplo.cultureos.com`).

## Convenções de código

- Textos de interface, mensagens de erro da API e documentação em português do
  Brasil.
- Back: regras de negócio em `service.py` ou num módulo próprio, rotas finas em
  `router.py`, validação no schema Pydantic. Respostas de erro com o motivo em
  `detail`.
- Front: componente por arquivo, testes ao lado (`*.test.tsx`), acessibilidade
  com rótulos e papéis ARIA (os testes buscam por papel e nome).

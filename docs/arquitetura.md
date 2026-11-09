# Arquitetura do Culture OS

## Visão geral

```mermaid
flowchart LR
  U[Navegador] -->|HTTP :80| F[frontend<br/>React + Vite<br/>Nginx]
  F -->|REST /api/v1 + JWT| B[backend<br/>FastAPI]
  B --> P[(PostgreSQL 15<br/>+ pgvector)]
  B -->|SMTP| M[Mailpit<br/>e-mail de teste]
  B -->|intenção| I[intent-router] --> O[Ollama<br/>modelo local]
  B -. reservado .-> R[(Redis)]
```

| Serviço | Imagem / build | Papel |
|---|---|---|
| `frontend` | `FrontEnd/Dockerfile` (build Vite servido pelo Nginx) | SPA em React 19 + TypeScript |
| `backend` | `BackEnd/Dockerfile` (Python 3.12) | API REST FastAPI em `/api/v1` |
| `postgres` | `pgvector/pgvector:pg15` | Dados e vetores dos documentos |
| `mailpit` | `axllent/mailpit` | Recebe os e-mails de redefinição de senha no ambiente local |
| `intent-router` + `ollama` | `IntentRouter/` e `ollama/ollama` | Classificação de intenção do assistente, com modelo local |
| `redis` | `redis:7-alpine` | Reservado para cache; ainda não usado pelo código |

O modelo de embeddings (`fastembed`) roda dentro do backend e fica salvo no
volume `fastembed_cache`.

## Back-end

Cada domínio é um módulo em `BackEnd/app/modules/` com `models.py`
(SQLAlchemy), `schemas.py` (Pydantic), `router.py` (rotas finas) e um
`service.py` ou módulo de regras.

| Módulo | Responsabilidade |
|---|---|
| `auth` | Login, token JWT, redefinição de senha por e-mail |
| `people` | Colaboradores, foto de perfil, organograma (`organization.py`) |
| `areas` | Áreas da empresa e membros |
| `documents` | Documentação por área, trechos e busca semântica |
| `procedures` | Procedimentos internos e fluxo de aprovação (`workflow.py`) |
| `pops` | Extração de texto de DOCX, divisão em trechos e embeddings |
| `goals` | Metas, aceite digital, pedidos de progresso (`progress.py`) |
| `attendance` | Faltas e atrasos, cálculo do P1 |
| `assessment` | Escalas e perguntas Likert, Avaliação 360°, PDCA (`assessment_360/pdca.py`) |
| `performance` | P2, potencial, 9-Box e gatilho de incongruência |
| `permissions` | Catálogo, grupos, `require_permission` |
| `routines` | Rotinas liberadas para cada pessoa |
| `notifications` | Pendências do sino |
| `assistant` | Encaminha perguntas ao roteador de intenção |

As tabelas são criadas no `startup` de `app/main.py`. Colunas novas entram com
`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`.

### Modelo de dados principal

```mermaid
erDiagram
  employees ||--o{ employees : "manager_id"
  areas ||--o{ employees : "area_id"
  areas ||--o{ documents : ""
  documents ||--o{ document_chunks : "vetor 384"
  employees ||--o{ goals : ""
  goals ||--o{ goal_acceptances : "trilha"
  goals ||--o{ goal_progress_requests : "pedido e aprovação"
  employees ||--o{ attendance_occurrences : ""
  employees ||--o{ evaluation_360_assessments : "avaliado"
  evaluation_360_assessments ||--o{ evaluation_360_answers : ""
  evaluation_360_assessments ||--o{ evaluation_360_submissions : ""
  employees ||--o{ potential_assessments : ""
  permission_groups ||--o{ permission_group_permissions : ""
  permission_groups ||--o{ permission_group_members : ""
```

A Avaliação 360° guarda participantes, pesos e o plano PDCA em colunas JSON.

## Autenticação e permissões

```mermaid
sequenceDiagram
  participant T as Tela
  participant A as API
  participant D as Banco
  T->>A: POST /auth/login (e-mail, senha)
  A->>D: confere bcrypt e se está ativo
  A-->>T: JWT (sub, ver)
  T->>A: rota com Authorization: Bearer
  A->>D: carrega a pessoa, confere ativo e versão do token
  A->>D: soma as permissões dos grupos (ou o padrão do papel)
  A-->>T: 200 ou 403
```

- **Permissões efetivas:** o papel `admin` tem todas; quem está em grupos tem a
  soma das permissões deles; quem não está em grupo fica com o padrão do papel
  (RH tem todas, os demais só respondem a 360°).
- **Hierarquia:** regras de equipe (ver metas e 9-Box da equipe, aprovar
  progresso, montar PDCA, avaliar potencial) usam `team_ids`, que percorre o
  organograma pelo `manager_id`.
- **Versão do token:** trocar a senha incrementa `auth_version`, e os tokens
  antigos deixam de valer.

## Pipeline de documentos

```mermaid
flowchart LR
  A[Upload DOCX/TXT/MD] --> B[Extrai o texto] --> C[Trechos de até 1.200<br/>caracteres com sobreposição]
  C --> D[fastembed<br/>paraphrase-multilingual-MiniLM-L12-v2] --> E[(document_chunks<br/>vector 384)]
  Q[Pergunta] --> D2[Embedding da pergunta] --> S[Distância de cosseno<br/>filtrada pelas áreas visíveis] --> R[Trechos mais parecidos]
```

## Front-end

- `src/pages/` tem uma tela por rota, com o teste ao lado; `src/api/` tem o
  cliente de cada módulo (`apiRequest` com o token da sessão).
- O roteamento é feito em `App.tsx` pelo caminho da URL, e `Topbar` concentra a
  navegação, o tema, a paleta e as notificações.
- As permissões do usuário vêm de `GET /permissions/me` (`usePermissions`).

## Decisões

| Decisão | Motivo |
|---|---|
| Embeddings e roteador de intenção locais | Não enviar texto da empresa nem dados pessoais a serviços externos (LGPD). |
| Permissões por rotina e ação em grupos | O RH ajusta o acesso sem mudar código; o papel fica só como padrão. |
| Hierarquia pelo organograma | O gestor vê e aprova só a própria equipe sem precisar de grupo por equipe. |
| Valor da meta só muda por aprovação | O 9-Box usa números conferidos pelo gestor. |
| Procedimento passa por gestor e gerente | O conhecimento da área é escrito por quem faz e conferido por duas lideranças antes de valer. |
| Aceite digital com foto da meta | Trilha de auditoria do que foi combinado; mudar o combinado reabre o aceite. |
| Tabelas criadas no startup | Simplicidade no ambiente da disciplina; migrações (Alembic) ficam para depois. |
| Seed pela própria API | Valida as regras e os cálculos de ponta a ponta com dados realistas. |

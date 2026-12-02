# Culture OS

Plataforma de gestão de cultura, desempenho e desenvolvimento de pessoas. O
Culture OS junta os quatro pilares da avaliação de cada colaborador numa tela
só, posiciona a pessoa no 9-Box e transforma o resultado em plano de
desenvolvimento.

Projeto da disciplina de Desenvolvimento de Sistemas, Ulbra Palmas, 2026/2,
feito pela BitStudioLabs.

## Os quatro pilares

| Pilar | O que mede | Onde fica |
|---|---|---|
| 1. Presença e disciplina | Faltas e atrasos; falta sem justificativa desconta do desempenho | Presença |
| 2. Entregas técnicas (OKR) | Quanto das metas aceitas foi entregue, no máximo 100% por meta | Metas e OKRs |
| 3. Comportamento (360°) | Avaliação Likert de gestor, pares, autoavaliação e liderados | Avaliação |
| 4. Potencial | Questionário da liderança: aprendizado, liderança e ambição | 9-Box |

**Desempenho (eixo X)** = 60% Metas + 40% Avaliação 360° − 5 pontos por falta
sem justificativa nos últimos 12 meses (até −20). **Potencial (eixo Y)** = média
do questionário, de 0 a 100. Os dois eixos definem um dos nove quadrantes do
9-Box.

## Funcionalidades

- **Acesso:** login, recuperação de senha por e-mail, foto de perfil, tema claro e
  escuro e paletas de cores.
- **Permissões:** grupos com permissões por rotina e ação (ver, cadastrar,
  alterar, excluir e responder), aplicadas na API e na tela. Página de rotinas
  com o que cada pessoa pode fazer.
- **Pessoas:** cadastro, edição, desativação e data de admissão; áreas da
  empresa; organograma em árvore com supervisor direto. O CPF não aparece nas
  listas.
- **Presença:** o RH lança, corrige e exclui faltas, atrasos e atestados;
  cada pessoa vê a própria presença e a da equipe, com o resumo do mês e o
  absenteísmo (P1).
- **Metas e OKRs:** cadastro, edição e exclusão; aceite digital do colaborador
  com trilha de auditoria; progresso informado pelo colaborador e aprovado pelo
  gestor, com histórico.
- **Avaliação 360°:** perguntas Likert, ciclos com participantes por
  perspectiva, respostas obrigatórias, anonimato, notas por perspectiva e plano
  de desenvolvimento (PDCA) montado pelo gestor.
- **9-Box:** matriz explicada, com a conta de cada pessoa, restrita pela
  hierarquia (cada um vê a própria equipe; a empresa inteira só com permissão) e
  alerta de incongruência para Estrela com menos de 6 meses de casa.
- **Documentação por área:** cada colaborador envia DOCX, TXT ou MD da própria
  área, com embeddings locais e busca semântica no pgvector. O documento só é
  publicado depois da aprovação do gestor e do gerente. Na caixa **Pergunte à
  documentação**, a pessoa escreve a dúvida e recebe os trechos mais parecidos,
  sem a pergunta sair do servidor.
- **Notificações:** avaliações pendentes, metas para aceitar, progressos e
  documentos para aprovar, prazos, lembretes de meta sem progresso aprovado há
  mais de 7 dias e alertas do 9-Box.
- **Auditoria:** `/api/v1/permissions/audit` registra ator e valores anterior/novo,
  com consulta restrita a `permissions.view`.

## Arquitetura

```text
Navegador ──► frontend (React 19 + Vite, servido pelo Nginx :80)
                 │ REST /api/v1 (JWT)
                 ▼
              backend (FastAPI :8000) ──► PostgreSQL 15 + pgvector (:5433)
                 │                     ──► Mailpit (e-mail de teste :8025)
                 └──► intent-router ──► Ollama (modelo local, opcional)
```

Detalhes em [`docs/arquitetura.md`](docs/arquitetura.md). Requisitos em
[`docs/requisitos.md`](docs/requisitos.md) e histórico em
[`docs/release_notes.md`](docs/release_notes.md). As rotas da API estão
explicadas em [`BackEnd/back.md`](BackEnd/back.md) e no Swagger
(`http://localhost:8000/docs`).

## Como rodar

Pré-requisito: Docker com Docker Compose.

```bash
cp .env.example .env          # ajuste SECRET_KEY e as senhas locais
docker compose up -d --build  # sobe tudo; na primeira vez baixa o modelo do Ollama
```

Com `ENVIRONMENT=development` (o padrão), o backend aceita a `SECRET_KEY` de
exemplo. Em qualquer outro ambiente, ele só sobe com uma chave própria de pelo
menos 32 caracteres, gerada com
`python -c "import secrets; print(secrets.token_urlsafe(48))"`.

Para subir mais rápido, sem o assistente de IA:

```bash
docker compose up -d postgres redis mailpit
docker compose up -d --build --no-deps backend frontend
```

| Serviço | Endereço |
|---|---|
| Aplicação | http://localhost |
| API e Swagger | http://localhost:8000/docs |
| Caixa de e-mail de teste (Mailpit) | http://localhost:8025 |
| PostgreSQL | `localhost:5433` |

O assistente de IA (`intent-router` e `ollama`) só é usado pela rota
`/api/v1/assistant/intent`; o resto do sistema funciona sem ele.

### Primeiro acesso

Crie o administrador inicial:

```bash
docker compose run --rm -it --no-deps -v "$PWD/BackEnd:/src" -w /src -e PYTHONPATH=/src \
  backend python criar_admin_inicial.py
```

Ou popule uma empresa fictícia completa, com 17 pessoas, metas, 360°
respondidas, 9-Box, planos e documentos:

```bash
docker compose exec backend python -m app.scripts.seed --password '<senha local>'
```

As pessoas do seed usam e-mails `@exemplo.cultureos.com`. A RH é
`helena.prado@exemplo.cultureos.com`. Para recriar, use `--reset`. Nenhuma senha
fica no repositório.

## Testes

```bash
# Back-end (no container, com SQLite em memória)
docker compose run --rm --no-deps -v "$PWD/BackEnd:/src" -v "$PWD/arquivos:/arquivos" \
  -w /src/tests -e PYTHONPATH=/src:/src/tests -e DATABASE_URL=postgresql://x:x@127.0.0.1:1/x \
  backend python -m unittest discover -s .

# Front-end
cd FrontEnd && npm ci && npm test && npm run lint && npm run build
```

## Estrutura

```text
BackEnd/          API FastAPI
  app/modules/    um módulo por domínio (people, goals, assessment, performance...)
  app/scripts/    seed de demonstração
  tests/          testes unittest
FrontEnd/         SPA React + TypeScript
  src/pages/      telas
  src/api/        cliente da API
IntentRouter/     roteador de intenção do assistente (Ollama local)
arquivos/         POPs de exemplo (DOCX)
docs/             requisitos, arquitetura, notas de versão e planejamento
```

## Versão atual

A versão 1.0 foi entregue em 13/11/2026. O que entrou em cada sprint está nas [notas de versão](docs/release_notes.md), e o passo a passo
para apresentar o sistema está no
[roteiro de demonstração](docs/demonstracao.md).

## Roadmap

- Assistente de IA no chat, usando a busca semântica da documentação, com
  anonimização antes de qualquer chamada externa.
- Fluxo da Banca de Calibração de Rampa (hoje há o alerta).
- Ponto eletrônico com marcação de entrada e saída, gerando as ocorrências de
  presença.
- Deploy público.

## Equipe

| Pessoa | GitHub |
|---|---|
| Antonio Paulo Pereira Fidel | AntonioPauloFidel |
| Euclides | Euclidespilon-Neto |
| Gabriela Araujo Reis | GabrielaAraujoReis |
| Sávio | saviodev0 |

## Uso de IA

Parte do código, dos testes e dos textos foi feita com apoio de assistentes de
IA (Claude Code, da Anthropic), sempre revisada e testada pelo time. Cada issue e
cada PR com apoio de IA diz isso na seção "Uso de IA". Regras para quem usa IA
neste repositório estão em [`AGENTS.md`](AGENTS.md).

## Licença

Distribuído sob a licença MIT. Veja o arquivo [`LICENSE`](LICENSE).

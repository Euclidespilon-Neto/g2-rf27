# Backend com Docker Compose

O ambiente completo é iniciado pelo `docker-compose.yml` na raiz do projeto.

## Serviços

- `frontend`: aplicação React servida pelo Nginx em `http://localhost`.
- `backend`: API FastAPI em `http://localhost:8000`.
- `postgres`: PostgreSQL 15, exposto localmente na porta `5433`.
- `redis`: Redis 7, exposto localmente na porta `6379`.
- `intent-router`: roteia perguntas usando o modelo local no Ollama.
- `ollama`: executa o modelo de IA localmente sem acesso ao PostgreSQL.

## Execução

Na raiz do repositório:

```bash
cp .env.example .env
docker compose up --build
```

Na primeira execução, o serviço `ollama-init` baixa o modelo configurado em
`OLLAMA_MODEL`. Esse download pode levar alguns minutos.

Para executar em segundo plano:

```bash
docker compose up --build -d
```

Para acompanhar os logs:

```bash
docker compose logs -f backend frontend
```

## Recuperação de senha

Na tela de login, **Esqueci minha senha** abre `/esqueci-senha`. A pessoa informa
o e-mail cadastrado e recebe um link para `/redefinir-senha`. O link vale por 30
minutos e só pode ser usado uma vez. Após a troca, a senha antiga e as sessões
anteriores deixam de funcionar.

No ambiente local, os e-mails ficam na caixa de testes em
`http://localhost:8025`. Eles não são enviados a endereços reais. Para testar:

1. Abra `http://localhost/login` e clique em **Esqueci minha senha**.
2. Informe o e-mail de uma conta existente.
3. Abra a caixa de testes, leia a mensagem e clique no link.
4. Defina uma nova senha e entre novamente.

Para enviar e-mails reais em outro ambiente, configure `SMTP_HOST`, `SMTP_PORT`,
`SMTP_FROM_EMAIL`, `SMTP_SECURITY` (`starttls` ou `ssl`), `SMTP_USERNAME` e
`SMTP_PASSWORD`. Configure também `FRONTEND_BASE_URL` com o endereço HTTPS do
sistema. Guarde as credenciais fora do repositório. A resposta da solicitação é
sempre a mesma para e-mails cadastrados ou não; cada endereço pode pedir até
três links por hora e cada origem até vinte.

O endpoint autenticado do roteador é:

```text
POST http://localhost:8000/api/v1/assistant/intent
```

Exemplo de corpo:

```json
{
  "question": "Como está o desempenho do projeto Fidel nos dois primeiros meses e a avaliação com os pares?"
}
```

O modelo retorna somente a intenção e as entidades. Ele não executa SQL e não
recebe credenciais nem acesso ao PostgreSQL.

## Foto de perfil

Após entrar, abra o menu com suas iniciais no canto superior direito e escolha
**Adicionar foto**. O mesmo menu permite **Substituir foto** ou **Remover foto**.
Sem foto, as iniciais continuam visíveis. São aceitos arquivos JPG, PNG e WebP
de até 2 MB. O servidor confere o arquivo e salva uma versão de 256 × 256 pixels.

As fotos ficam no volume persistente `profile_photos` do Docker Compose, separado
dos arquivos da aplicação. Reiniciar ou recriar os serviços não apaga as fotos.
Para uma instalação sem Docker, configure `PROFILE_PHOTOS_DIR` com um diretório
persistente e gravável pelo servidor. A API autenticada usa somente a conta da
pessoa conectada: `GET`, `PUT` e `DELETE /api/v1/profile/photo`. No `PUT`, envie
o arquivo no campo `photo` de um formulário multipart.

## Avaliação 360° e 9-Box

O RH cria a escala e as perguntas em `POST /api/v1/surveys/scales` e
`POST /api/v1/surveys/questions`. Depois abre a avaliação em
`POST /api/v1/assessment/360/`, informando o colaborador e os participantes com
sua perspectiva (`manager`, `peer`, `self` ou `subordinate`).

Cada participante responde pelo endpoint
`PUT /api/v1/assessment/360/{assessment_id}/questions/{question_id}/response`
e confirma com `POST /api/v1/assessment/360/{assessment_id}/finalize`.

- Se faltar resposta obrigatória, a API retorna `422` com `missing_questions`
  e não registra o envio.
- Quem não participa da avaliação recebe `403`. Um segundo envio retorna `409`.
- Quando todos enviam, a avaliação fica `completed` e recebe a nota com os pesos
  Gestor 50%, Pares 30% e Autoavaliação 20%.
- As respostas de `GET /api/v1/assessment/360/` não expõem quem avaliou.
- Cada participante vê o que falta responder em `GET /api/v1/assessment/360/pending`
  e retoma suas respostas em `GET /api/v1/assessment/360/{assessment_id}/responses`.
- O RH encerra uma avaliação parada em `POST /api/v1/assessment/360/{assessment_id}/close`.
  Ela conclui com as respostas recebidas; sem nenhuma resposta, a API retorna `409`.
- `GET /api/v1/assessment/360/{assessment_id}/results` traz a nota por perspectiva.
  O RH pode consultar a qualquer momento; o avaliado, somente após a conclusão.
- Com menos de 2 respostas de liderados, a média deles fica oculta. Com menos de 2
  respostas de pares, todas as médias ficam ocultas, porque a do par poderia ser
  calculada a partir da nota geral.

Plano de desenvolvimento (PDCA): `PUT /api/v1/assessment/360/{assessment_id}/pdca`
grava a etapa (`plan`, `do`, `check` ou `act`), até 10 objetivos e até 20 ações
com competência, ação, prazo e concluída.

- Monta o plano o supervisor da pessoa no organograma ou quem tem
  `assessments.update`.
- O avaliado só pode marcar o campo concluída das ações. Qualquer outra mudança
  retorna `403`.
- O plano volta em `pdca` nas respostas da avaliação.

No front-end, as telas ficam em `/assessments` e `/nine-box`.

O 9-Box é restrito pelo organograma:

- Cada pessoa vê o próprio 9-Box e o de quem está abaixo dela no organograma,
  em qualquer nível. Quem não supervisiona ninguém vê só o próprio.
- A empresa inteira só aparece para quem tem `nine_box.view` (CEO, RH).
- `GET /api/v1/performance/nine-box` devolve só quem está nesse alcance, e
  `GET /api/v1/performance/nine-box/{employee_id}` fora dele retorna `403`.
- `POST /api/v1/performance/potential/{employee_id}` exige `potential.create` e
  vale só para a própria equipe, a não ser que a pessoa também tenha
  `nine_box.view`. Ninguém avalia o próprio potencial.

- Eixo X = 60% OKR + 40% 360° menos 5 pontos por falta não justificada nos últimos
  12 meses, com desconto máximo de 20 pontos e nota mínima 0.
- Cada meta conta no máximo 100% no OKR.
- Eixo Y = média do questionário de potencial, convertida de 1 a 5 para 0 a 100.
- Faixas dos eixos: baixo abaixo de 50, médio de 50 a 74,99 e alto a partir de 75.
- Se faltar dado, `quadrant` vem nulo e `missing` informa o que falta.
- Gatilho de incongruência: quem é **Estrela** com menos de 6 meses de casa
  (183 dias, pela `admission_date`) vem com `incongruent: true` e
  `tenure_months`. Quem tem `nine_box.view` recebe um alerta nas notificações
  para levar o caso à Banca de Calibração de Rampa.

## Colaboradores

- `GET /api/v1/people/` lista os colaboradores **sem CPF**. Sem uma das
  permissões de lista, a pessoa só vê a si mesma.
- `GET /api/v1/people/{employee_id}` traz um colaborador para a própria pessoa
  ou quem tem `employees.view`. O CPF só vem para a própria pessoa ou quem tem
  `employees.update`.
- `PATCH /api/v1/people/{employee_id}`, com `employees.update`, corrige nome,
  e-mail, CPF, telefone, cargo, nascimento, admissão e carga horária. E-mail ou
  CPF de outra pessoa retorna `409`. Senha e papel não mudam por aqui.
- `admission_date` é a data de admissão, opcional e nunca no futuro (`422`).
- `POST /api/v1/people/{employee_id}/deactivate` e `/activate`, com
  `employees.delete`, desativam e reativam. Quem está inativo não entra e sai do
  organograma e do 9-Box, mas os dados ficam. Ninguém desativa a si mesmo.

## Procedimentos internos (removido)

O módulo de Procedimentos saiu do projeto porque duplicava a Documentação por
área (história #291). As tabelas antigas ficam no banco, sem uso. Para apagá-las:

```bash
docker compose exec postgres psql -U postgres -d culture_os \
  -c 'DROP TABLE IF EXISTS procedure_reviews, procedures, procedure_categories'
```

## Presença

Faltas, atrasos e outras ocorrências ficam em `attendance_occurrences` e
alimentam o P1 (absenteísmo) e o redutor de faltas do Eixo X.

- `POST /api/v1/attendance/`, com `attendance.create`, lança a ocorrência:
  `employee_id`, `occurrence_date`, `occurrence_type` (`absence`, `lateness` ou
  `other`), `duration_hours` (até 24), `is_justified` e `notes`. Data no futuro
  dá `422`. A ocorrência guarda quem lançou (`registered_by_id`).
- `PUT /api/v1/attendance/{id}`, com `attendance.update`, corrige a ocorrência,
  e `DELETE /api/v1/attendance/{id}`, com `attendance.delete`, apaga.
- As permissões de lançar, corrigir e excluir podem ser atribuídas a qualquer
  grupo na tela de Permissões.
- Ninguém lança, altera nem exclui a própria presença (`403`), mesmo com a
  permissão.
- Cada pessoa vê a própria presença e a da equipe abaixo dela no organograma;
  com `attendance.view`, a de todos. Vale para
  `GET /api/v1/attendance/employee/{id}` (com `start_date` e `end_date`
  opcionais) e para `GET /api/v1/attendance/p1/{id}` (mês completo).
- `GET /api/v1/attendance/summary?month=AAAA-MM` devolve uma linha por pessoa
  ativa visível, com horas previstas, faltas justificadas e não justificadas,
  atrasos e absenteísmo. Sem carga horária cadastrada, o percentual vem `null`.

A tela fica em `/presenca`.

## Metas e progresso

O RH ou o gestor cadastra a meta em `POST /api/v1/goals/`, com `goals.create`.
Antes de valer, a meta precisa do **aceite digital** do colaborador:

- `POST /api/v1/goals/{goal_id}/accept`, só para o dono, registra o aceite.
  A tabela `goal_acceptances` guarda quem aceitou, quando e como a meta estava
  (título, alvo, unidade e datas). `GET /api/v1/goals/{goal_id}/acceptances`
  traz essa trilha.
- Meta sem aceite não conta no P2 nem no 9-Box e não recebe progresso (`409`).
- Se o RH ou o gestor muda título, alvo, unidade ou datas de uma meta aceita, o
  aceite é reaberto. O aceite antigo continua na trilha.
- Quem tem metas para aceitar recebe um aviso nas notificações.

Depois, quem informa o progresso é o próprio colaborador, e o gestor aprova:

- `POST /api/v1/goals/{goal_id}/progress-requests` recebe `requested_value` e
  `note` (opcional). Só o dono da meta pode pedir, e o valor da meta não muda
  ainda. Cada meta tem no máximo um pedido aguardando (`409`), e meta cancelada
  não recebe progresso.
- Aprova ou recusa o supervisor da pessoa, direto ou acima dela no
  organograma, ou quem tem `goals.update` (RH). Ninguém revisa o próprio pedido.
- `POST /api/v1/goals/progress-requests/{id}/approve` aplica o valor. A meta
  fica concluída ao atingir o alvo e volta para em andamento se o valor cair.
- `POST /api/v1/goals/progress-requests/{id}/reject` exige `comment` com o
  motivo e não muda a meta.
- `GET /api/v1/goals/progress-requests` lista os pedidos que a pessoa pode
  aprovar, que também aparecem nas notificações. `GET
  /api/v1/goals/{goal_id}/progress-requests` traz o histórico da meta.
- `GET /api/v1/goals/` mostra as próprias metas e as da equipe abaixo no
  organograma; com `goals.view`, as de todos. Cada meta traz o último pedido em
  `latest_request`.
- `PATCH /api/v1/goals/{goal_id}`, com `goals.update`, corrige título,
  descrição, alvo, unidade, datas e situação (`active` ou `cancelled`). O valor
  atual não muda por aqui. Mudar o alvo conclui ou reabre a meta.
- `DELETE /api/v1/goals/{goal_id}`, com `goals.delete`, apaga a meta e o
  histórico de progresso dela.

## Permissões e rotinas

As permissões são organizadas por rotina e ação, no catálogo de
`app/modules/permissions/catalog.py`. A chave segue o formato `rotina.ação`, por
exemplo `goals.create`. As ações são `view` (Ver), `create` (Cadastrar),
`export` (Exportar), `create` (Cadastrar), `update` (Alterar), `delete`
(Excluir) e `answer` (Responder), e cada rotina só tem as que fazem sentido:

| Rotina | Ver | Exportar | Cadastrar | Alterar | Excluir | Responder |
|---|---|---|---|---|---|---|
| `employees` Colaboradores | sim | organograma | sim | sim | sim | — |
| `goals` Metas e OKRs | sim | metas | sim | sim | sim | — |
| `assessments` Avaliação 360° | resultados de todos | resultados 360° | abrir ciclos | encerrar ciclos | — | sim |
| `assessment_questions` Perguntas da 360° | — | — | escalas e perguntas | perguntas | — | — |
| `nine_box` 9-Box | empresa inteira | — | — | — | — | — |
| `potential` Avaliação de potencial | — | — | registrar para a equipe | — | — | — |
| `permissions` Permissões | sim | — | criar grupos | grupos, permissões e membros | excluir grupos | — |

`GET /api/v1/permissions/` devolve essa tabela. O RH organiza as pessoas em grupos:

- `GET` e `POST /api/v1/permissions/groups` listam e criam grupos.
  `GET`, `PATCH` e `DELETE /api/v1/permissions/groups/{group_id}` consultam,
  alteram nome e descrição e excluem. O nome é único: repetir retorna `409`.
- `PUT /api/v1/permissions/groups/{group_id}/permissions` substitui todas as
  permissões do grupo. `POST` e `DELETE .../permissions/{chave}` adicionam ou
  retiram uma só. Chave fora do catálogo retorna `422` no corpo e `404` na URL.
- `POST` e `DELETE .../members/{employee_id}` adicionam ou removem uma pessoa.
- Ver grupos exige `permissions.view`; criar, `permissions.create`; alterar
  dados, permissões e membros, `permissions.update`; excluir, `permissions.delete`.
  Sem a ação, a API retorna `403`.

As permissões de cada pessoa são calculadas assim:

- Papel `admin` tem todas, sempre, para ninguém ficar trancado fora do sistema.
- Quem está em grupos tem a soma das permissões desses grupos.
- Quem não está em nenhum grupo fica com o padrão do papel: RH tem todas, e os
  demais só `assessments.answer`.
- Quem está em um grupo só responde às avaliações se algum grupo dele tiver
  `assessments.answer`.
- Ver as próprias metas, o próprio 9-Box e o da equipe abaixo no organograma
  vale para todos e não depende de permissão.
- Chaves salvas que saíram do catálogo são ignoradas.

`GET /api/v1/permissions/me` devolve as permissões do usuário logado, e
`GET /api/v1/routines/` devolve só as rotinas liberadas para ele. Para proteger
uma rota nova, use `Depends(require_permission("rotina.ação"))`, de
`app/modules/permissions/dependencies.py`.

### Exportação de relatórios

Com `goals.export`, `assessments.export` e `employees.export`, a tela `/relatorios`
gera CSV de metas, avaliações 360° e organograma, com filtro opcional por área.
Metas mantêm o escopo da própria equipe quando não há `goals.view`; avaliações
exigem também `assessments.view`. A 360°
não exporta avaliadores ou respostas, e oculta a nota final quando a regra de
anonimato suprime alguma perspectiva. O organograma não inclui e-mail nem CPF.

A tela fica em `/permissoes`.

## Áreas e documentação

As áreas da empresa ficam em `/api/v1/areas/`. Todos os logados listam as áreas,
porque elas aparecem nos cadastros. Criar, alterar e excluir exigem
`areas.create`, `areas.update` e `areas.delete`.

- O nome é único: repetir retorna `409`.
- `POST` e `DELETE /api/v1/areas/{area_id}/members/{employee_id}` colocam ou
  tiram um colaborador da área. Cada pessoa fica em uma área só, então entrar em
  outra move de onde estava.
- O cadastro de colaborador aceita `area_id`, e a listagem devolve `area_name`.
- Área com colaboradores ou documentos não pode ser excluída (`409`).

A documentação fica em `/api/v1/documents/`:

- `POST` recebe `multipart/form-data` com `name`, `area_id` e `file` (DOCX, TXT
  ou MD, até 10 MB). Qualquer pessoa logada envia para a própria área e pode
  omitir `area_id` (outra área retorna `403`, e sem área `409`). Quem tem
  `documents.create` (RH) escolhe qualquer área.
- O texto é extraído e dividido em trechos de até 500 caracteres, com 80 de
  sobreposição. Cada trecho passa pelo mesmo modelo de embeddings dos POPs
  (`paraphrase-multilingual-mpnet-base-v2`, local) e é salvo com o vetor em
  `document_chunks`. O arquivo original fica guardado para download.
- `GET /` lista os documentos (filtro opcional `?area_id=`), `GET /{id}` traz um
  documento e `GET /{id}/file` baixa o arquivo. `DELETE /{id}` apaga os trechos
  junto: o autor exclui o próprio antes de publicar, e `documents.delete` exclui
  qualquer um.
- `POST /search` recebe `question`, `limit` e, opcionais, `area_id` e
  `category_id`, e devolve os trechos mais parecidos pela distância de cosseno
  no pgvector. Só entram documentos publicados das áreas que a pessoa vê.
- Quem tem `documents.view` vê os publicados de todas as áreas. Os demais veem
  os publicados da própria área. Todos veem os próprios, em qualquer situação.

**Aprovação.** O documento novo segue a hierarquia de quem enviou (`status`):

- O envio vai para `pending_supervisor` (supervisor direto do autor).
  `POST /{id}/approve` passa para `pending_manager` (supervisor do gestor) e, na
  etapa do gerente, publica (`published`). `POST /{id}/reject` exige `comment` e
  devolve ao autor (`rejected`).
- Quem falta na cadeia é pulado; sem ninguém acima do autor, o envio já publica.
- Aprova a etapa o gestor ou o gerente esperado, ou quem tem `documents.update`
  (RH). Quem tem `documents.update` também publica direto o que envia. Ninguém
  aprova o próprio documento.
- `PUT /{id}/file` é o reenvio do autor com o arquivo corrigido: os embeddings
  são refeitos e a aprovação recomeça. Publicado não pode ser trocado (`409`).
- `GET /approvals` lista o que espera a aprovação de quem está logado, que
  também aparece no sino. Gestor e gerente veem os documentos da equipe que
  aguardam aprovação. A trilha fica em `document_reviews` e volta em `reviews`,
  junto com `current_reviewer_name` e `rejection_reason`.
- Os documentos enviados antes da aprovação existir continuam publicados.

**Categorias.** O RH cadastra as categorias em `/api/v1/document-categories/`:

- Todos listam. Criar, renomear e excluir exigem `document_categories.create`,
  `update` e `delete`.
- O nome é único sem diferenciar maiúsculas (`409`), e categoria com documentos
  não pode ser excluída (`409`). Renomear muda o nome em todos os documentos.
- O envio aceita `category_id` (vazio é sem categoria, e uma que não existe
  retorna `422`), e a listagem aceita o filtro `?category_id=`. A resposta traz
  `category_id` e `category_name`.

### Organograma

Cada colaborador tem uma área (`area_id`) e um supervisor direto (`manager_id`).

- `GET /api/v1/people/org-chart` devolve os colaboradores ativos com nome,
  e-mail, cargo, área e supervisor, sem CPF nem outros dados pessoais. Todos os
  logados podem consultar. A árvore sai do `manager_id`: quem não tem
  supervisor ativo fica na raiz.
- `GET /api/v1/people/org-chart?as_of=AAAA-MM-DD` mostra a situação na data
  escolhida, incluindo quem estava ativo. O histórico começa no primeiro
  snapshot da implantação; datas anteriores retornam `422`.
- `PATCH /api/v1/people/{employee_id}/organization` altera `area_id` e
  `manager_id` (só os campos enviados) e exige `employees.update`. Enviar `null`
  tira a área ou o supervisor.
- Mudanças de área, supervisor e ativação/desativação salvam snapshots para
  permitir a consulta histórica.
- O supervisor precisa existir e estar ativo, não pode ser a própria pessoa e
  não pode estar abaixo dela na árvore, para não formar ciclo. Nesses casos a
  API retorna `422`.
- O cadastro de colaborador também aceita `manager_id`.

O modelo é baixado na primeira vez e fica no volume `fastembed_cache`, para não
baixar de novo quando o container é recriado.
Ao subir com vetores antigos de 384 dimensões, a API refaz os trechos salvos
com o modelo novo antes de aceitar buscas. Os textos e arquivos permanecem no banco.

## Seed de demonstração

Para validar o sistema com dados, o seed cria uma empresa fictícia com
17 pessoas em 5 áreas, supervisores, grupos de permissão, metas, ocorrências de
presença, Avaliações 360° respondidas, potencial e documentação com
embeddings. Ele passa pela própria API: cada pessoa faz login e responde a sua
parte da 360°, então as notas e o 9-Box saem dos cálculos reais.

```bash
docker compose exec backend python -m app.scripts.seed --password 'sua-senha-local'
```

- As pessoas do seed usam e-mails `@exemplo.cultureos.com`. A senha vem de
  `--password` ou da variável `SEED_PASSWORD`; sem nenhuma das duas, o script
  gera uma e mostra no final. Não versione essa senha.
- Duas avaliações ficam com o gestor sem responder, três progressos de meta
  ficam aguardando aprovação e duas metas ficam aguardando aceite, para testar
  as pendências. Três pessoas já têm plano de desenvolvimento. Dois documentos
  esperam aprovação: o do Pedro está com a Juliana (gestora) e o da Camila, com
  o Marcos (gerente). O seed também cadastra as categorias da documentação
  Onboarding, Operações, Cultura, RH e TI e classifica os documentos. Todos têm data de
  admissão, e o Lucas Martins, Estrela recém-contratado, gera um alerta de
  incongruência.
- Rodar de novo recusa, para não duplicar. Com `--reset`, o script apaga só o
  que o seed criou e cria tudo de novo. As áreas ficam, porque podem ter outros
  dados.
- As áreas com o mesmo nome de uma que já existe são reaproveitadas, e as
  perguntas novas da 360° passam a valer também para as avaliações abertas.

Para parar os serviços:

```bash
docker compose down
```

Os dados do PostgreSQL e do Redis ficam nos volumes `postgres_data` e
`redis_data`. Para remover também os dados persistidos:

```bash
docker compose down -v
```

Não use essa última opção em um ambiente que contenha dados importantes.

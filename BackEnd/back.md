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

## Envio da Avaliação 360°

Com um token de participante, envie as respostas pelo endpoint
`PUT /api/v1/assessment/360/{assessment_id}/questions/{question_id}/response`.
Depois, confirme o envio com `POST /api/v1/assessment/360/{assessment_id}/finalize`.

- Se faltar resposta obrigatória, a API retorna `422` com `missing_questions`
  e não registra o envio.
- Se todas estiverem respondidas, a API retorna `200`, `status: "completed"`,
  `submitted_at` e a mensagem `Avaliação enviada com sucesso.`.
- `GET /api/v1/assessment/360/{assessment_id}/submission` mostra `pending` ou
  `completed` para o participante autenticado. Um segundo envio retorna `409`.

O registro fica na tabela `evaluation_360_submissions`, separado por avaliação
e participante. Os endpoints de avaliação e perguntas ainda usam as estruturas
temporárias em memória existentes no projeto.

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

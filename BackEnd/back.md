# Backend com Docker Compose

O ambiente completo é iniciado pelo `docker-compose.yml` na raiz do projeto.

## Serviços

- `frontend`: aplicação React servida pelo Nginx em `http://localhost`.
- `backend`: API FastAPI em `http://localhost:8000`.
- `postgres`: PostgreSQL 15, exposto localmente na porta `5433`.
- `redis`: Redis 7, exposto localmente na porta `6379`.

## Execução

Na raiz do repositório:

```bash
cp .env.example .env
docker compose up --build
```

Para executar em segundo plano:

```bash
docker compose up --build -d
```

Para acompanhar os logs:

```bash
docker compose logs -f backend frontend
```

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

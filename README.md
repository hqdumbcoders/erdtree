# Erdtree

Core service for the Slotty platform, responsible for Slots, Products, and
Master–Client relationships.

## Stack

- Python >= 3.15
- FastAPI
- SQLAlchemy 2
- Alembic
- PostgreSQL
- uv

## Development requirements

- Python 3.15+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Make for the shortcut commands below
- Docker for PostgreSQL

## Quick start

Run from the repository root:

Preparation stage
```sh
uv python install 3.15
uv python pin 3.15
```

```sh
make init          # Create .venv and sync dependencies
cp sample.env .env # Configure the database and auth settings
docker compose up -d db
make migrate       # Apply database migrations
make run           # Start the API at http://0.0.0.0:8000
```

Without Make:

```sh
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --host localhost --port 8000
```

Run everything with Docker Compose (the backend applies migrations on start):

```sh
docker compose up
docker compose up --build # use if you need to rebuild image for the service
```

### Environment

`.env` is not committed; use `sample.env` as the template.

- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` — PostgreSQL credentials
- `POSTGRES_HOST` — PostgreSQL host, `localhost` by default
- `POSTGRES_PORT` — PostgreSQL port, `5432` by default
- `AUTH_SECRET_KEY` — must match the GLADOS signing secret
- `GLADOS_BASE_URL` — Glados API address used to verify Client accounts,
  `http://localhost:8001` by default. It applies to `make run` and the test
  suite only: inside the `backend` container the address is fixed to
  `http://host.docker.internal:8001`, because `localhost` there is the container.
- `TEST_DATABASE_URL` — database used by the test suite

## Migrations

```sh
make migrate       # alembic upgrade head
make migrate-down  # alembic downgrade -1
```

## Tests

The test suite uses a real PostgreSQL database:

```sh
docker compose up -d db_test
make test
```

## Endpoints

- `/docs` — interactive API documentation
- `/status` — service status: `{"status":"OK"}`
- `/ping` — returns `"pong"`
- `/` — redirects to `/status`

### Product

All Product endpoints require a GLADOS access token. Domain rules and a request
example are in [`docs/entities/product.md`](docs/entities/product.md).

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/products` | Create a Product for the current Master |
| `GET` | `/api/v1/products/{product_id}` | Read an owned Product |
| `PUT` | `/api/v1/products/{product_id}` | Partially update an owned Product |
| `DELETE` | `/api/v1/products/{product_id}` | Soft-delete an owned Product |

### Client

All Client endpoints require a GLADOS access token. Domain rules and request
examples are in [`docs/entities/client.md`](docs/entities/client.md).

Erdtree verifies the Client account through `GET /api/v1/users/{user_id}` in
Glados. Glados serves port 8000 by default, which conflicts with Erdtree's own
port, so start it on 8001 from the Glados repository:

```sh
cd ../glados
uv run uvicorn app.main:app --port 8001
```

`GLADOS_BASE_URL` applies to `make run` and the test suite. The `backend`
container always reaches the host's port 8001 through `host.docker.internal`;
that address is fixed in `docker-compose.yaml`, so run Glados on the host rather
than inside Compose and edit the compose file to point the container elsewhere.

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/clients` | Add a Glados account to the current Master's list |
| `GET` | `/api/v1/clients` | List the current Master's Clients |

## Dependencies and code

```sh
uv add <package>       # Add a dependency and update uv.lock
uv add --dev <package> # Add a development dependency
uv sync                # Sync the local environment with the lockfile
```

Application entry point: `app/main.py`. HTTP handlers: `app/handlers/`.

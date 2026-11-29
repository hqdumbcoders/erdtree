# Erdtree

Core service for the Slotty platform, responsible for Slots and Products.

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

## Dependencies and code

```sh
uv add <package>       # Add a dependency and update uv.lock
uv add --dev <package> # Add a development dependency
uv sync                # Sync the local environment with the lockfile
```

Application entry point: `app/main.py`. HTTP handlers: `app/handlers/`.

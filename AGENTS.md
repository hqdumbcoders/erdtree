# Erdtree

Erdtree is the Slotty core service responsible for Slots, Products, and
Master–Client relationships. The service is in early development: distinguish
implemented behavior from planned features, and confirm requirements before
introducing service contracts.

## Project map

- `app/main.py` creates the FastAPI application and includes the API router.
- `app/handlers/__init__.py` assembles routers; `app/handlers/root.py` implements
  the root, status, and ping endpoints. `app/handlers/v1/` contains the versioned
  API: the Product and Client routes.
- `app/models/`, `app/schemas/`, `app/repositories/`, and `app/services/` hold the
  SQLAlchemy models, Pydantic schemas, and the repository/service layers.
- `app/glados.py` is the HTTP adapter used to verify Client accounts in Glados.
- `app/config.py` and `app/database.py` provide settings and the database session;
  `alembic/` contains schema migrations.
- `tests/` contains integration tests against PostgreSQL.
- `pyproject.toml` defines Python requirements and dependencies; `uv.lock` locks
  them. `Makefile` provides local setup, run, migration, lint, and test shortcuts.
- `README.md` is the starting point for setup and current endpoint information.

## Local development

The project requires Python 3.15+ and `uv`. From the repository root:

- `make init` creates `.venv` and syncs dependencies.
- `cp sample.env .env` configures the `POSTGRES_*` settings, `AUTH_SECRET_KEY`,
  `GLADOS_BASE_URL`, and the test database URL. Never commit `.env`.
- `docker compose up -d db` (and `db_test` for tests) starts PostgreSQL.
- `make migrate` applies Alembic migrations; `make migrate-down` reverts one.
- `make run` starts the API at `http://localhost:8000`; `/docs` serves the
  interactive API documentation.
- `make test` runs the integration tests against `db_test`.
- `make lint` runs Ruff checks and formatting.
- `uv add <package>` updates the dependency declaration and lockfile.

For behavior changes, add meaningful tests and run `make test` and `make lint`.
Report any checks that could not be run. Documentation-only changes do not need
application tests.

Keep the README's setup, run commands, and endpoint descriptions aligned with
implemented behavior when those change. Do not commit local environments or
`.env` files.

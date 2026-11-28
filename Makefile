# App config
PROJECT := erdtree
PYTHON_VERSION := 3.15
RUN := uv run


# Requirements management
venv init:
	uv venv --prompt erdtree --clear .venv
	uv sync

clean:
	rm -rf .venv dist .pytest_cachce .ruff_cache


# App management
run:
	$(RUN) uvicorn --host 0.0.0.0 --port 8000 app.main:app


# DB management
migrate:
	$(RUN) alembic upgrade head

migrate-down:
	$(RUN) alembic downgrade -1


# Tests run
test:
	$(RUN) pytest

lint:
	$(RUN) ruff check --fix
	$(RUN) ruff format

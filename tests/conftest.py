import os
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = dotenv_values(ROOT / ".env")

TEST_DATABASE_URL = (
    os.environ.get("TEST_DATABASE_URL")
    or ENV_FILE.get("TEST_DATABASE_URL")
    or "postgresql+psycopg://erdtree:erdtree@localhost:5433/erdtree_test"
)
test_database_url = make_url(TEST_DATABASE_URL)
if test_database_url.drivername != "postgresql+psycopg":
    raise RuntimeError("TEST_DATABASE_URL must use the postgresql+psycopg driver")
if not all(
    (test_database_url.username, test_database_url.host, test_database_url.database)
):
    raise RuntimeError("TEST_DATABASE_URL must include user, host, and database")
os.environ["POSTGRES_USER"] = test_database_url.username or ""
os.environ["POSTGRES_PASSWORD"] = test_database_url.password or ""
os.environ["POSTGRES_DB"] = test_database_url.database or ""
os.environ["POSTGRES_HOST"] = test_database_url.host or "localhost"
os.environ["POSTGRES_PORT"] = str(test_database_url.port or 5432)
os.environ["AUTH_SECRET_KEY"] = "test-secret-key-that-is-long-enough-123"

import httpx
import jwt
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from alembic import command
from app.config import settings
from app.database import get_db
from app.dependencies import get_glados_api
from app.glados import GladosApi
from app.main import app
from app.security import ALGORITHM

engine = create_engine(settings.database_url, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def make_access_token(
    master_id: uuid.UUID,
    *,
    token_type: str = "access",
    expired: bool = False,
) -> str:
    expires_at = datetime.now(UTC) + (
        timedelta(seconds=-1) if expired else timedelta(minutes=5)
    )
    payload = {
        "sub": str(master_id),
        "role": "user",
        "type": token_type,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.AUTH_SECRET_KEY, algorithm=ALGORITHM)


@pytest.fixture(scope="session")
def test_engine():
    return engine


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    return config


@pytest.fixture(scope="session", autouse=True)
def migrated_database(alembic_config: Config) -> Config:
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS master_clients CASCADE"))
        connection.execute(text("DROP TABLE IF EXISTS products CASCADE"))
        connection.execute(text("DROP TABLE IF EXISTS alembic_version CASCADE"))

    command.upgrade(alembic_config, "head")
    yield alembic_config
    command.downgrade(alembic_config, "base")


@pytest.fixture(autouse=True)
def clean_tables(migrated_database: Config) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE TABLE master_clients RESTART IDENTITY CASCADE")
        )
        connection.execute(text("TRUNCATE TABLE products RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture()
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def fresh_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def master_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture()
def other_master_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture()
def client_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture()
def access_token():
    return make_access_token


@pytest.fixture()
def encode_token():
    def build(payload: dict) -> str:
        return jwt.encode(payload, settings.AUTH_SECRET_KEY, algorithm=ALGORITHM)

    return build


@pytest.fixture()
def auth_headers():
    def build(master_id: uuid.UUID) -> dict[str, str]:
        return {"Authorization": f"Bearer {make_access_token(master_id)}"}

    return build


@pytest.fixture()
def glados_api():
    clients: list[GladosApi] = []

    def build(handler) -> GladosApi:
        api = GladosApi(
            "http://glados.test",
            transport=httpx.MockTransport(handler),
        )
        clients.append(api)
        return api

    yield build

    for api in clients:
        api.close()


@pytest.fixture()
def glados(glados_api):
    def build(handler) -> GladosApi:
        api = glados_api(handler)
        app.dependency_overrides[get_glados_api] = lambda: api
        return api

    yield build

    app.dependency_overrides.pop(get_glados_api, None)

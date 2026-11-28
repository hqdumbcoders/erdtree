from alembic.config import Config
from sqlalchemy import Engine, inspect

from alembic import command


def table_exists(engine: Engine, table_name: str) -> bool:
    return table_name in inspect(engine).get_table_names()


def test_migrations_apply_and_revert(
    alembic_config: Config, test_engine: Engine
) -> None:
    command.downgrade(alembic_config, "base")
    assert table_exists(test_engine, "products") is False

    command.upgrade(alembic_config, "head")
    assert table_exists(test_engine, "products") is True

    command.check(alembic_config)

import pytest
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.engine import Connection

from alembic import command
from app.infrastructure.database.session import engine


@pytest.fixture(scope="session", autouse=True)
def migrate_database() -> None:
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clear_database() -> None:
    with engine.begin() as connection:
        truncate_application_tables(connection)


def truncate_application_tables(connection: Connection) -> None:
    schema = connection.dialect.default_schema_name
    assert schema is not None
    tables = [
        name
        for name in inspect(connection).get_table_names(schema=schema)
        if name != "alembic_version"
    ]
    if tables:
        quote_identifier = connection.dialect.identifier_preparer.quote_identifier
        qualified_tables = ", ".join(
            f"{quote_identifier(schema)}.{quote_identifier(name)}" for name in tables
        )
        connection.exec_driver_sql(
            f"TRUNCATE TABLE {qualified_tables} RESTART IDENTITY CASCADE"
        )

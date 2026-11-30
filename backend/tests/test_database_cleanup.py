from uuid import uuid4

from sqlalchemy import Column, Integer, MetaData, Table, func, select, text
from sqlalchemy.schema import CreateSchema

from app.infrastructure.database.session import engine
from tests.fixtures_database import truncate_application_tables


def test_cleanup_discovers_application_tables_and_preserves_other_schemas() -> None:
    other_schema = f"cleanup_test_{uuid4().hex}"
    with engine.connect() as connection, connection.begin() as transaction:
        schema = connection.dialect.default_schema_name
        assert schema is not None
        metadata = MetaData()
        application_table = Table(
            'cleanup "quoted":table', metadata, Column("id", Integer), schema=schema
        )
        other_table = Table(
            "cleanup_test", metadata, Column("id", Integer), schema=other_schema
        )
        version_table = Table(
            "alembic_version", MetaData(), autoload_with=connection, schema=schema
        )
        connection.execute(CreateSchema(other_schema))
        metadata.create_all(connection)
        connection.execute(application_table.insert().values(id=1))
        connection.execute(other_table.insert().values(id=1))
        version_count = connection.scalar(
            select(func.count()).select_from(version_table)
        )
        connection.execute(text("SET LOCAL search_path TO pg_temp, public"))

        truncate_application_tables(connection)

        assert (
            connection.scalar(select(func.count()).select_from(application_table)) == 0
        )
        assert connection.scalar(select(func.count()).select_from(other_table)) == 1
        assert (
            connection.scalar(select(func.count()).select_from(version_table))
            == version_count
        )
        transaction.rollback()

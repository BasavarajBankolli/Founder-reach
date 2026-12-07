"""Applies migrations. If the database was created by an earlier create_all() (no alembic_version
table), it is stamped at head instead of re-creating tables."""
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from app.db.session import engine


def run() -> str:
    cfg = Config("alembic.ini")
    tables = inspect(engine).get_table_names()
    if "users" in tables and "alembic_version" not in tables:
        command.stamp(cfg, "head")
        return "stamped existing database"
    command.upgrade(cfg, "head")
    return "migrated"


if __name__ == "__main__":
    print("db:", run())

"""Creates tables. (Alembic migration is added in the next milestone.)"""
from app.db.base import Base
from app.db.session import engine
import app.models  # noqa: F401

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("tables ready")

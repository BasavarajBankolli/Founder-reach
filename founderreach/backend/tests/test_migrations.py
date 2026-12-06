import os
import subprocess
import sys
from pathlib import Path
from sqlalchemy import create_engine, inspect
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from app.db.base import Base
import app.models as _models  # noqa: F401

BACKEND = Path(__file__).resolve().parent.parent


def _run(db: Path):
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db}"}
    return subprocess.run([sys.executable, "-m", "scripts.init_db"], cwd=BACKEND, env=env, capture_output=True, text=True)


def test_fresh_database_migrates_and_matches_models(tmp_path):
    db = tmp_path / "m.db"; r = _run(db)
    assert r.returncode == 0 and "migrated" in r.stdout, r.stderr
    eng = create_engine(f"sqlite:///{db}")
    assert set(Base.metadata.tables) <= set(inspect(eng).get_table_names())
    with eng.connect() as c:
        assert compare_metadata(MigrationContext.configure(c), Base.metadata) == []   # no drift between models and migration


def test_existing_create_all_database_is_stamped_not_recreated(tmp_path):
    db = tmp_path / "old.db"
    eng = create_engine(f"sqlite:///{db}"); Base.metadata.create_all(eng)
    r = _run(db)
    assert r.returncode == 0 and "stamped" in r.stdout, r.stderr
    assert _run(db).stdout.strip().endswith("migrated")        # second run is a normal upgrade (no-op)

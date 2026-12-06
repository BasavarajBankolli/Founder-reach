import json
import pytest
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import Founder, Startup
from scripts import seed

DATA = json.loads(seed.DATA.read_text(encoding="utf-8"))


def test_every_record_has_sources_and_no_guessed_emails():
    for s in DATA:
        assert s["source_url"].startswith("https://"), s["name"]
        assert s["founders"], f"{s['name']} has no founders; keep it in pending_research.json"
        for f in s["founders"]:
            assert f["source_url"].startswith("https://"), f["name"]
            # no email may be recorded unless it was published; none have been collected so far
            assert f.get("public_email", "unknown") == "unknown" or f.get("email_status") == "published"
            assert f.get("email_status", "unknown") in ("unknown", "published")


def test_seed_is_idempotent(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.db.base import Base
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    monkeypatch.setattr(seed, "engine", eng)
    monkeypatch.setattr(seed, "SessionLocal", sessionmaker(bind=eng, expire_on_commit=False))
    assert seed.run() == (len(DATA), sum(len(s["founders"]) for s in DATA))
    seed.run()
    with seed.SessionLocal() as db:
        assert len(db.scalars(select(Startup)).all()) == len(DATA)
        assert len(db.scalars(select(Founder)).all()) == sum(len(s["founders"]) for s in DATA)

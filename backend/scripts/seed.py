"""Idempotent seed: python -m scripts.seed  (reads data/startups_seed.json)."""
import json
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import select
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Founder, FounderSource, Startup, StartupSource
import app.models  # noqa: F401

DATA = Path(__file__).resolve().parent.parent / "data" / "startups_seed.json"


def run(path: Path = DATA) -> tuple[int, int]:
    Base.metadata.create_all(engine)
    items = json.loads(path.read_text(encoding="utf-8"))
    ns = nf = 0
    with SessionLocal() as db:
        for it in items:
            if not it.get("source_url"):
                raise ValueError(f"{it.get('name')}: source_url is required")
            when = datetime.fromisoformat(it["verified_on"]).replace(tzinfo=timezone.utc)
            s = db.scalar(select(Startup).where(Startup.name == it["name"])) or Startup(name=it["name"])
            for k in ("website", "description", "industry", "location", "stage", "funding_info", "tech_stack", "source_url"):
                setattr(s, k, it.get(k, [] if k == "tech_stack" else "unknown"))
            s.last_verified_at = when
            s.sources = [StartupSource(url=u, note=n) for u, n in it.get("sources", [[it["source_url"], "primary"]])]
            db.add(s); db.flush(); ns += 1
            for fd in it.get("founders", []):
                f = db.scalar(select(Founder).where(Founder.startup_id == s.id, Founder.name == fd["name"])) \
                    or Founder(startup_id=s.id, name=fd["name"])
                for k in ("designation", "linkedin_url", "background", "public_email", "email_status", "source_url"):
                    setattr(f, k, fd.get(k, "unknown" if k != "designation" else "Founder"))
                f.last_verified_at = when
                f.sources = [FounderSource(url=u, note=n) for u, n in fd.get("sources", [[fd["source_url"], "primary"]])]
                db.add(f); nf += 1
        db.commit()
    return ns, nf


if __name__ == "__main__":
    print("startups: %d, founders: %d" % run())

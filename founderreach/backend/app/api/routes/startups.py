from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload
from app.api.deps import admin_user, current_user
from app.db.session import get_db
from app.models import Founder, FounderSource, Startup, StartupSource, User

router = APIRouter(tags=["startups"])


class StartupIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    website: str = "unknown"
    description: str = "unknown"
    industry: str = "unknown"
    location: str = "unknown"
    stage: str = "unknown"
    funding_info: str = "unknown"
    tech_stack: list[str] = []
    source_url: str = Field(min_length=8, max_length=500)  # every record needs a source


class FounderIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    designation: str = "Founder"
    linkedin_url: str = "unknown"
    background: str = "unknown"
    public_email: str = "unknown"
    email_status: str = Field(default="unknown", pattern="^(unknown|published|syntax_ok|mx_ok|verified)$")
    source_url: str = Field(min_length=8, max_length=500)


def startup_dict(s: Startup, full: bool = False) -> dict:
    d = {c: getattr(s, c) for c in ("id", "name", "website", "description", "industry", "location", "stage",
                                    "funding_info", "tech_stack", "source_url")}
    d["last_verified_at"] = s.last_verified_at
    d["founders"] = [founder_dict(f) for f in s.founders]
    if full:
        d["sources"] = [{"url": x.url, "note": x.note} for x in s.sources]
    return d


def founder_dict(f: Founder, full: bool = False) -> dict:
    d = {c: getattr(f, c) for c in ("id", "startup_id", "name", "designation", "linkedin_url", "background",
                                    "public_email", "email_status", "source_url")}
    d["last_verified_at"] = f.last_verified_at
    if full:
        d["sources"] = [{"url": x.url, "note": x.note} for x in f.sources]
    return d


@router.get("/startups")
def list_startups(q: str = "", industry: str = "", location: str = "", stage: str = "", skill: str = "",
                  limit: int = Query(60, le=200), offset: int = 0,
                  _: User = Depends(current_user), db: Session = Depends(get_db)):
    stmt = select(Startup).options(selectinload(Startup.founders)).order_by(Startup.name)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Startup.name.ilike(like), Startup.description.ilike(like)))
    if industry:
        stmt = stmt.where(Startup.industry == industry)
    if location:
        stmt = stmt.where(Startup.location.ilike(f"%{location}%"))
    if stage:
        stmt = stmt.where(Startup.stage == stage)
    rows = db.scalars(stmt).all()
    if skill:  # JSON containment differs per DB; filter in Python (dataset is small)
        sk = skill.lower()
        rows = [r for r in rows if any(sk == t.lower() for t in r.tech_stack or []) or sk in (r.description or "").lower()]
    return {"total": len(rows), "items": [startup_dict(r) for r in rows[offset:offset + limit]]}


@router.get("/startups/{sid}")
def get_startup(sid: int, _: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.get(Startup, sid)
    if not s:
        raise HTTPException(404, "Startup not found")
    return startup_dict(s, full=True)


@router.get("/founders/{fid}")
def get_founder(fid: int, _: User = Depends(current_user), db: Session = Depends(get_db)):
    f = db.get(Founder, fid)
    if not f:
        raise HTTPException(404, "Founder not found")
    d = founder_dict(f, full=True)
    d["startup"] = startup_dict(f.startup)
    return d


@router.get("/filters")
def filter_options(_: User = Depends(current_user), db: Session = Depends(get_db)):
    col = lambda c: sorted({v for v in db.scalars(select(c)).all() if v and v != "unknown"})
    return {"industries": col(Startup.industry), "locations": col(Startup.location), "stages": col(Startup.stage)}


# ---- Admin-only CRUD (the startup DB is shared; regular users are read-only) ----
@router.post("/startups", status_code=201)
def create_startup(body: StartupIn, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    if db.scalar(select(Startup).where(Startup.name == body.name)):
        raise HTTPException(409, "Startup already exists")
    s = Startup(**body.model_dump(), last_verified_at=datetime.now(timezone.utc))
    s.sources.append(StartupSource(url=body.source_url, note="primary"))
    db.add(s); db.commit()
    return startup_dict(s, full=True)


@router.put("/startups/{sid}")
def update_startup(sid: int, body: StartupIn, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    s = db.get(Startup, sid)
    if not s:
        raise HTTPException(404, "Startup not found")
    for k, v in body.model_dump().items():
        setattr(s, k, v)
    s.last_verified_at = datetime.now(timezone.utc)
    db.commit()
    return startup_dict(s, full=True)


@router.delete("/startups/{sid}", status_code=204)
def delete_startup(sid: int, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    s = db.get(Startup, sid)
    if not s:
        raise HTTPException(404, "Startup not found")
    db.delete(s); db.commit()


@router.post("/startups/{sid}/founders", status_code=201)
def create_founder(sid: int, body: FounderIn, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    if not db.get(Startup, sid):
        raise HTTPException(404, "Startup not found")
    f = Founder(startup_id=sid, **body.model_dump(), last_verified_at=datetime.now(timezone.utc))
    f.sources.append(FounderSource(url=body.source_url, note="primary"))
    db.add(f); db.commit()
    return founder_dict(f, full=True)


@router.put("/founders/{fid}")
def update_founder(fid: int, body: FounderIn, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    f = db.get(Founder, fid)
    if not f:
        raise HTTPException(404, "Founder not found")
    for k, v in body.model_dump().items():
        setattr(f, k, v)
    f.last_verified_at = datetime.now(timezone.utc)
    db.commit()
    return founder_dict(f, full=True)


@router.delete("/founders/{fid}", status_code=204)
def delete_founder(fid: int, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    f = db.get(Founder, fid)
    if not f:
        raise HTTPException(404, "Founder not found")
    db.delete(f); db.commit()

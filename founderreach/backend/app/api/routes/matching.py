from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.api.deps import current_user
from app.api.routes.startups import startup_dict
from app.db.session import get_db
from app.models import CandidateProfile, Founder, MatchResult, SavedStartup, Startup, User
from app.services import explain_service, matching_service

router = APIRouter(tags=["matching"])


def _match_dict(m: MatchResult, f: Founder) -> dict:
    return {"founder_id": f.id, "founder_name": f.name, "designation": f.designation,
            "startup_id": f.startup_id, "startup_name": f.startup.name, "industry": f.startup.industry,
            "location": f.startup.location, "score": m.score, "factors": m.factors,
            "unknown": [x["name"] for x in m.factors if x["unknown"]], "explanation": m.explanation,
            "email_status": f.email_status}


@router.post("/matches/run")
def run_matches(user: User = Depends(current_user), db: Session = Depends(get_db)):
    prof = db.scalar(select(CandidateProfile).where(CandidateProfile.user_id == user.id))
    if not prof or not prof.approved:
        raise HTTPException(400, "Approve your profile first")
    founders = db.scalars(select(Founder).options(selectinload(Founder.startup))).all()
    cache: dict[int, dict] = {}
    for f in founders:
        r = cache.get(f.startup_id) or matching_service.score_match(prof.data, startup_dict(f.startup))
        cache[f.startup_id] = r
        m = db.scalar(select(MatchResult).where(MatchResult.user_id == user.id, MatchResult.founder_id == f.id))
        if not m:
            m = MatchResult(user_id=user.id, founder_id=f.id); db.add(m)
        m.score, m.factors = r["score"], r["factors"]
        m.explanation = explain_service.template_reason(r)  # instant; LLM version is on demand
    db.commit()
    return {"count": len(founders)}


@router.get("/matches")
def list_matches(sort: str = "score", min_score: float = 0, user: User = Depends(current_user),
                 db: Session = Depends(get_db)):
    rows = db.execute(select(MatchResult, Founder).join(Founder, Founder.id == MatchResult.founder_id)
                      .options(selectinload(Founder.startup))
                      .where(MatchResult.user_id == user.id, MatchResult.score >= min_score)).all()
    items = [_match_dict(m, f) for m, f in rows]
    items.sort(key=(lambda x: x["startup_name"]) if sort == "name" else (lambda x: -x["score"]))
    return {"items": items}


@router.post("/matches/{founder_id}/explain")
def explain(founder_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    m = db.scalar(select(MatchResult).where(MatchResult.user_id == user.id, MatchResult.founder_id == founder_id))
    f = db.get(Founder, founder_id)
    if not m or not f:
        raise HTTPException(404, "Run matching first")
    result = {"factors": m.factors, "unknown": [x["name"] for x in m.factors if x["unknown"]]}
    text, source = explain_service.llm_reason(result, f.startup.name)
    m.explanation = text; db.commit()
    return {"explanation": text, "source": source}


@router.get("/saved")
def saved(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"startup_ids": db.scalars(select(SavedStartup.startup_id).where(SavedStartup.user_id == user.id)).all()}


@router.post("/saved/{startup_id}", status_code=201)
def save(startup_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Startup, startup_id):
        raise HTTPException(404, "Startup not found")
    if not db.scalar(select(SavedStartup).where(SavedStartup.user_id == user.id, SavedStartup.startup_id == startup_id)):
        db.add(SavedStartup(user_id=user.id, startup_id=startup_id)); db.commit()
    return {"saved": True}


@router.delete("/saved/{startup_id}", status_code=204)
def unsave(startup_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(SavedStartup).where(SavedStartup.user_id == user.id, SavedStartup.startup_id == startup_id))
    if row:
        db.delete(row); db.commit()

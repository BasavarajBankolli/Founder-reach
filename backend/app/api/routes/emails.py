from datetime import datetime
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.api.routes.startups import founder_dict, startup_dict
from app.db.session import get_db
from app.models import CandidateProfile, EmailDraft, Founder, OutreachEvent, User
from app.services import email_gen_service, email_service

router = APIRouter(prefix="/emails", tags=["emails"])
MANUAL = ("drafted", "contacted", "replied", "archived")   # test_sent can only be set by actually test-sending


class GenerateIn(BaseModel):
    founder_id: int
    draft_id: int | None = None   # set to regenerate an existing draft


class EditIn(BaseModel):
    subject: str = Field(min_length=1, max_length=150)
    body: str = Field(min_length=1, max_length=3000)


class StatusIn(BaseModel):
    status: Literal["drafted", "contacted", "replied", "archived"]


def _event(db: Session, draft_id: int, kind: str, detail: str = ""):
    db.add(OutreachEvent(draft_id=draft_id, kind=kind, detail=detail[:300]))


def _own(db: Session, user: User, draft_id: int) -> EmailDraft:
    d = db.scalar(select(EmailDraft).where(EmailDraft.id == draft_id, EmailDraft.user_id == user.id))
    if not d:
        raise HTTPException(404, "Draft not found")
    return d


def draft_dict(db: Session, d: EmailDraft) -> dict:
    f = db.get(Founder, d.founder_id)
    last = db.scalar(select(func.max(OutreachEvent.created_at)).where(OutreachEvent.draft_id == d.id))
    return {"id": d.id, "founder_id": d.founder_id, "founder_name": f.name, "startup_name": f.startup.name,
            "subject": d.subject, "body": d.body, "status": d.status, "generated_by": d.generated_by,
            "word_count": len(d.body.split()), "created_at": d.created_at, "last_activity": last or d.updated_at}


@router.post("/generate", status_code=201)
def generate(body: GenerateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    prof = db.scalar(select(CandidateProfile).where(CandidateProfile.user_id == user.id))
    if not prof or not prof.approved:
        raise HTTPException(400, "Approve your profile first")
    f = db.get(Founder, body.founder_id)
    if not f:
        raise HTTPException(404, "Founder not found")
    facts = email_gen_service.build_facts({**prof.data, "name": prof.data.get("name") or user.name},
                                          startup_dict(f.startup), founder_dict(f))
    res = email_gen_service.generate_email(facts)
    if body.draft_id:
        d = _own(db, user, body.draft_id)
        if d.founder_id != f.id:
            raise HTTPException(400, "Draft belongs to a different founder")
        d.subject, d.body, d.generated_by = res["subject"], res["body"], res["source"]
        kind = "regenerated"
    else:
        d = EmailDraft(user_id=user.id, founder_id=f.id, subject=res["subject"], body=res["body"],
                       generated_by=res["source"], status="drafted")
        db.add(d); db.flush(); kind = "generated"
    _event(db, d.id, kind, f"by {res['source']}")
    db.commit()
    return {**draft_dict(db, d), "notes": res["notes"]}


@router.get("")
def list_drafts(q: str = "", status: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(EmailDraft).where(EmailDraft.user_id == user.id).order_by(EmailDraft.created_at.desc())).all()
    items = [draft_dict(db, d) for d in rows]
    if status:
        items = [i for i in items if i["status"] == status]
    if q:
        ql = q.lower()
        items = [i for i in items if ql in (i["founder_name"] + i["startup_name"] + i["subject"]).lower()]
    return {"items": items}


@router.get("/{draft_id}")
def get_draft(draft_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = _own(db, user, draft_id)
    events = db.scalars(select(OutreachEvent).where(OutreachEvent.draft_id == d.id).order_by(OutreachEvent.created_at)).all()
    return {**draft_dict(db, d), "events": [{"kind": e.kind, "detail": e.detail, "at": e.created_at} for e in events]}


@router.put("/{draft_id}")
def edit(draft_id: int, body: EditIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = _own(db, user, draft_id)
    d.subject, d.body = body.subject.strip(), body.body.strip()
    _event(db, d.id, "edited"); db.commit()
    return draft_dict(db, d)


@router.post("/{draft_id}/test-send")
def test_send(draft_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """No recipient input exists. The email goes to the logged-in user's own address, never a founder."""
    d = _own(db, user, draft_id)
    clash = db.scalar(select(Founder.id).where(func.lower(Founder.public_email) == user.email.lower()))
    if clash:   # defence in depth: never deliver to an address stored as a founder's email
        raise HTTPException(403, "Your account email matches a founder email; test sending is blocked")
    f = db.get(Founder, d.founder_id)
    try:
        mode = email_service.send_test_email(user.email, d.subject, d.body, d.id, f.name)
    except email_service.SendError as e:
        _event(db, d.id, "test_send_failed", str(e)); db.commit()
        raise HTTPException(502, f"Could not send the test email. {e}")
    if d.status == "drafted":
        d.status = "test_sent"
    _event(db, d.id, "test_sent", f"to yourself via {mode}"); db.commit()
    return {"sent_to": user.email, "mode": mode, "status": d.status}


@router.patch("/{draft_id}/status")
def set_status(draft_id: int, body: StatusIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Manual tracking only. 'contacted' and 'replied' are what YOU record; the app never sends to founders."""
    d = _own(db, user, draft_id)
    d.status = body.status
    _event(db, d.id, "status_manual", body.status); db.commit()
    return draft_dict(db, d)

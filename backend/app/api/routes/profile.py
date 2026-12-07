from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models import CandidateProfile, CandidateSkill, User
from app.schemas.profile import ParsedResume, ProfileData
from app.services import resume_service

router = APIRouter(prefix="/profile", tags=["profile"])


@router.post("/parse", response_model=ParsedResume)
async def parse(file: UploadFile = File(...), user: User = Depends(current_user)):
    """Returns a DRAFT for the user to review. Nothing is saved here."""
    if file.content_type not in ("application/pdf", "application/x-pdf") and not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(415, "Only PDF files are accepted")
    limit = get_settings().max_upload_bytes
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"File too large (max {limit // 1024 // 1024} MB)")
    try:
        profile, method = resume_service.parse_resume(data)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return ParsedResume(profile=profile, method=method)


@router.get("", response_model=dict)
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.scalar(select(CandidateProfile).where(CandidateProfile.user_id == user.id))
    return {"approved": bool(p and p.approved), "profile": p.data if p else ProfileData().model_dump()}


@router.put("", response_model=dict)
def save_profile(body: ProfileData, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """User-approved profile. Saved only after explicit review."""
    p = db.scalar(select(CandidateProfile).where(CandidateProfile.user_id == user.id))
    if not p:
        p = CandidateProfile(user_id=user.id); db.add(p)
    p.data = body.model_dump(); p.approved = True
    db.flush()
    p.skills.clear()
    db.flush()   # run the DELETEs first, otherwise re-saving the same skill names hits the unique constraint
    seen = set()
    for kind, names in (("skill", body.skills), ("language", body.languages)):
        for n in names:
            if n.lower() not in seen:
                seen.add(n.lower()); p.skills.append(CandidateSkill(name=n[:80], kind=kind))
    if body.name and not user.name:
        user.name = body.name
    db.commit()
    return {"approved": True, "profile": p.data}

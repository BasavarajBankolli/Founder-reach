from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.db.session import get_db
from app.models import EmailDraft, OutreachEvent, User

router = APIRouter(prefix="/outreach", tags=["outreach"])
STATUSES = ["drafted", "test_sent", "contacted", "replied", "archived"]


@router.get("/stats")
def stats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    counts = dict(db.execute(select(EmailDraft.status, func.count()).where(EmailDraft.user_id == user.id)
                             .group_by(EmailDraft.status)).all())
    test_sends = db.scalar(select(func.count()).select_from(OutreachEvent).join(EmailDraft, EmailDraft.id == OutreachEvent.draft_id)
                           .where(EmailDraft.user_id == user.id, OutreachEvent.kind == "test_sent"))
    return {"by_status": {s: counts.get(s, 0) for s in STATUSES}, "total": sum(counts.values()), "test_sends": test_sends or 0}

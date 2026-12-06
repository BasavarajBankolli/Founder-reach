from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.security import decode_token
from app.db.session import get_db
from app.models import User


def current_user(fr_token: str | None = Cookie(default=None), db: Session = Depends(get_db)) -> User:
    uid = decode_token(fr_token) if fr_token else None
    user = db.get(User, uid) if uid else None
    if not user:
        raise HTTPException(401, "Not authenticated")
    return user


def admin_user(user: User = Depends(current_user)) -> User:
    from app.core.config import get_settings
    admins = {e.strip().lower() for e in get_settings().admin_emails.split(",") if e.strip()}
    if user.email.lower() not in admins:
        raise HTTPException(403, "Admin only")
    return user

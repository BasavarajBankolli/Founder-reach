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

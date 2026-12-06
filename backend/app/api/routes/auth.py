from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.security import create_token, hash_password, verify_password
from app.db.session import get_db
from app.models import User
from app.schemas import LoginIn, SignupIn, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_cookie(resp: Response, user_id: int):
    resp.set_cookie("fr_token", create_token(user_id), httponly=True, samesite="lax",
                    max_age=60 * 60 * 24, path="/")


@router.post("/signup", response_model=UserOut, status_code=201)
def signup(body: SignupIn, resp: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=email, name=body.name, password_hash=hash_password(body.password))
    db.add(user); db.commit()
    _set_cookie(resp, user.id)
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, resp: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    _set_cookie(resp, user.id)
    return user


@router.post("/logout", status_code=204)
def logout(resp: Response):
    resp.delete_cookie("fr_token", path="/")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user

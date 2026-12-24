import hashlib
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, event, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, with_loader_criteria

from backend.accounts import LoginSession, Owned, User
from backend.database import get_db
from backend.services.hubspot_sessions import hubspot_sessions

router = APIRouter(prefix="/api/auth", tags=["Accounts"])
hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_urlsafe(24))
production = os.getenv("APP_ENV") == "production"
cookie_samesite = (os.getenv("COOKIE_SAMESITE") or "strict").strip().lower()
if cookie_samesite not in {"strict", "lax", "none"}:
    raise RuntimeError("COOKIE_SAMESITE must be one of: strict, lax, none.")
_cookie_secure_env = os.getenv("COOKIE_SECURE", "").strip().lower()
if _cookie_secure_env in {"true", "1", "yes"}:
    cookie_secure = True
elif _cookie_secure_env in {"false", "0", "no"}:
    cookie_secure = False
else:
    cookie_secure = production or cookie_samesite == "none"
if cookie_samesite == "none":
    cookie_secure = True
secret = os.getenv("JWT_SECRET") or (None if production else secrets.token_urlsafe(48))
if not secret or len(secret) < 32:
    raise RuntimeError("Set JWT_SECRET to a random secret of at least 32 characters.")
issuer, audience = "salesgenie", "salesgenie-workspace"
bearer = HTTPBearer(auto_error=False)
attempts = defaultdict(deque)
lock = threading.Lock()


def profile(user):
    return {key: getattr(user, key) for key in ("id", "email", "name", "role", "demo", "theme")}


@event.listens_for(Session, "do_orm_execute")
def scope_reads(state):
    user = state.session.info.get("user")
    if user is None or not state.is_select:
        return
    if user.role == "salesperson":
        owner = user.id
        rule = with_loader_criteria(Owned, lambda row: row.owner_id == owner, include_aliases=True)
    else:
        members = select(User.id).where(User.workspace == user.workspace)
        rule = with_loader_criteria(Owned, lambda row: row.owner_id.in_(members), include_aliases=True)
    state.statement = state.statement.options(rule)


@event.listens_for(Session, "before_flush")
def assign_owner(db, *_):
    from backend.models import Lead
    for item in set(db.new) | set(db.dirty):
        if isinstance(item,Lead) and item.lead_status=="Closed Won" and not item.first_won_on:
            item.first_won_on=datetime.utcnow().date()
    user = db.info.get("user")
    if user:
        for row in db.new:
            if isinstance(row, Owned) and row.owner_id is None:
                row.owner_id = user.id
                if getattr(row, "lead_id", None):
                    lead = db.get(Lead, row.lead_id)
                    if lead:
                        row.owner_id = lead.owner_id


def forbidden():
    return HTTPException(401, "Please sign in to continue.")


def current_user(auth: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    if not auth:
        raise forbidden()
    try:
        claims = jwt.decode(auth.credentials, secret, algorithms=["HS256"], issuer=issuer, audience=audience,
                            options={"require": ["sub","sid","exp","iat","iss","aud"]})
        session = db.get(LoginSession, claims["sid"])
        user = db.get(User, int(claims["sub"]))
        if not user or not user.active or not session or session.user_id != user.id or session.expires <= datetime.utcnow():
            raise forbidden()
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise forbidden()
    db.info["user"] = user
    db.info["session_id"] = session.id
    return user


def manager(user=Depends(current_user)):
    if user.role not in {"manager","admin"}:
        raise HTTPException(403, "A workspace manager is required.")
    return user


def admin(user=Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "An administrator is required.")
    return user


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize(cls, value):
        return value.lower().strip()


class Registration(Credentials):
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")
    password: str = Field(min_length=10, max_length=128)


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def issue(response, session, user, refresh):
    now = datetime.now(timezone.utc)
    claims = dict(sub=str(user.id), sid=session.id, iss=issuer, aud=audience, iat=now, exp=now+timedelta(minutes=10))
    response.set_cookie("sg_refresh", refresh, httponly=True, secure=cookie_secure, samesite=cookie_samesite,
                        path="/api/auth", max_age=7*86400)
    response.headers["Cache-Control"] = "no-store"
    return {"access_token": jwt.encode(claims, secret, algorithm="HS256"), "user": profile(user)}


def check_browser(request: Request):
    if request.headers.get("X-SalesGenie-Request") != "1":
        raise HTTPException(403, "Missing request verification header.")


def throttle(request: Request):
    ip = request.client.host if request.client else "local"
    now = time.monotonic()
    with lock:
        queue = attempts[ip]
        while queue and queue[0] < now - 60:
            queue.popleft()
        if len(queue) >= 25:
            raise HTTPException(429, "Too many attempts. Try again in one minute.")
        queue.append(now)


def matches(user, password):
    try:
        return hasher.verify(user.password_hash if user and user.active else dummy_hash, password)
    except VerificationError:
        return False


@router.post("/register", status_code=201, dependencies=[Depends(throttle)])
def register(payload: Registration, db=Depends(get_db)):
    user = User(email=payload.email, name=payload.name.strip(), password_hash=hasher.hash(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Account could not be created with that email.")
    return profile(user)


@router.post("/login", dependencies=[Depends(throttle), Depends(check_browser)])
def login(payload: Credentials, response: Response, db=Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    if not matches(user, payload.password) or not user or not user.active:
        raise HTTPException(401, "Invalid email or password.")
    value = secrets.token_urlsafe(48)
    session = LoginSession(user_id=user.id, refresh_hash=digest(value), expires=datetime.utcnow()+timedelta(days=7))
    db.add(session)
    db.commit()
    return issue(response, session, user, value)


@router.post("/refresh", dependencies=[Depends(check_browser)])
def refresh(request: Request, response: Response, db=Depends(get_db)):
    previous = digest(request.cookies.get("sg_refresh", ""))
    value = secrets.token_urlsafe(48)
    session = db.scalar(select(LoginSession).where(LoginSession.refresh_hash == previous))
    if not session or session.expires <= datetime.utcnow():
        raise forbidden()
    user = db.get(User, session.user_id)
    if not user or not user.active:
        raise forbidden()
    changed = db.execute(update(LoginSession).where(LoginSession.refresh_hash == previous).values(refresh_hash=digest(value)))
    if changed.rowcount != 1:
        db.rollback()
        raise forbidden()
    db.commit()
    return issue(response, session, user, value)


@router.post("/logout", dependencies=[Depends(check_browser)], status_code=204)
def logout(request: Request, response: Response, db=Depends(get_db)):
    session_id = db.scalar(delete(LoginSession).where(
        LoginSession.refresh_hash == digest(request.cookies.get("sg_refresh", ""))
    ).returning(LoginSession.id))
    db.commit()
    if session_id:
        hubspot_sessions.disconnect(session_id)
    response.delete_cookie("sg_refresh", path="/api/auth", httponly=True, secure=cookie_secure, samesite=cookie_samesite)


@router.get("/me")
def me(user=Depends(current_user)):
    return profile(user)


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")


@router.patch("/me", dependencies=[Depends(check_browser)])
def update_profile(payload: ProfileUpdate, user=Depends(current_user), db=Depends(get_db)):
    user.name = payload.name
    db.commit()
    return profile(user)


class Preferences(BaseModel):
    theme: Literal["light","dark","system"]


@router.put("/preferences")
def preferences(payload: Preferences, user=Depends(current_user), db=Depends(get_db)):
    user.theme = payload.theme
    db.commit()
    return profile(user)


@router.post("/password", status_code=204)
def password_change(payload: PasswordChange, user=Depends(current_user), db=Depends(get_db)):
    if not matches(user, payload.current_password):
        raise HTTPException(400, "Current password is incorrect.")
    user.password_hash = hasher.hash(payload.new_password)
    session_ids = db.scalars(delete(LoginSession).where(
        LoginSession.user_id == user.id
    ).returning(LoginSession.id)).all()
    db.commit()
    for session_id in session_ids:
        hubspot_sessions.disconnect(session_id)

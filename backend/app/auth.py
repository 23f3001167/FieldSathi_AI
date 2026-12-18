import hashlib
import os
import secrets
import time

import jwt
from argon2 import PasswordHasher
from fastapi import Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .db import Login, Org, Session, User, session

secret = os.getenv("APP_SECRET", "")
if len(secret) < 32:
    raise RuntimeError("Set APP_SECRET via setup")
hashpw = PasswordHasher()


def require(ok, code=403, msg="Permission denied"):
    if not ok:
        raise HTTPException(code, msg)


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


class Credentials(BaseModel):
    name: str = Field(min_length=2, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=12, max_length=200)


def info(u):
    return {
        "id": u.id,
        "role": u.role,
        "name": u.name,
        "org": u.org,
        "active": u.active,
    }


def issue(db, u, response):
    raw = secrets.token_urlsafe(40)
    login = Login(org=u.org, user=u.id, digest=digest(raw), expires=time.time() + 86400)
    db.add(login)
    db.commit()
    token = jwt.encode(
        {"sub": u.id, "sid": login.id, "exp": int(time.time()) + 900},
        secret,
        algorithm="HS256",
    )
    for name, value, age in [("access", token, 900), ("refresh", raw, 86400)]:
        response.set_cookie(
            name,
            value,
            max_age=age,
            httponly=True,
            secure=os.getenv("COOKIE_SECURE") == "true",
            samesite="strict",
            path="/api/v1",
        )
    return info(u)


def current(request: Request, db: Session = Depends(session)):
    try:
        claims = jwt.decode(request.cookies["access"], secret, algorithms=["HS256"])
    except (KeyError, jwt.InvalidTokenError):
        raise HTTPException(401, "Sign in")
    u = db.get(User, claims["sub"])
    l = db.get(Login, claims["sid"])
    require(
        u and u.active and l and l.user == u.id and l.expires > time.time(),
        401,
        "Session expired",
    )
    return u


def register(api):
    @api.post("/login")
    def login(body: Credentials, response: Response, db: Session = Depends(session)):
        u = db.query(User).filter_by(name=body.name, active=True).first()
        try:
            ok = u and hashpw.verify(u.password, body.password)
        except Exception:
            ok = False
        require(ok, 401, "Check account and password")
        return issue(db, u, response)

    @api.post("/refresh")
    def refresh(request: Request, response: Response, db: Session = Depends(session)):
        q = db.query(Login).filter_by(digest=digest(request.cookies.get("refresh", "")))
        l = q.first()
        require(l and l.expires > time.time(), 401, "Sign in again")
        u = db.get(User, l.user)
        require(u and u.active and q.delete() == 1, 401, "Sign in again")
        return issue(db, u, response)

    @api.post("/logout")
    def logout(request: Request, response: Response, db: Session = Depends(session)):
        db.query(Login).filter_by(
            digest=digest(request.cookies.get("refresh", ""))
        ).delete()
        db.commit()
        for name in ("access", "refresh"):
            response.delete_cookie(name, path="/api/v1")
        return {"ok": True}

    @api.get("/me")
    def me(u: User = Depends(current), db: Session = Depends(session)):
        org = db.get(Org, u.org)
        return {**info(u), "organization": org.name, "days": org.days}

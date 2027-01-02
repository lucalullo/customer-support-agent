import secrets
from typing import Annotated, Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import Connection, text

from support.bootstrap import digest, lock_setup
from support.db import audit, engine, transaction

router = APIRouter()
DB = Annotated[Connection, Depends(transaction)]
Role = Literal["admin", "operator", "supervisor"]
passwords = PasswordHasher()
dummy = passwords.hash(secrets.token_urlsafe())
cookie = "support_session"


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(pattern=r"^[a-z0-9._-]{3,48}$")
    password: SecretStr = Field(min_length=15, max_length=128)


class Setup(Credentials):
    token: SecretStr = Field(max_length=100)


class NewUser(Credentials):
    role: Role


class Account(BaseModel):
    id: int
    username: str
    role: Role
    active: bool


def throttle(request: Request, data: Credentials) -> None:
    address = request.client.host if request.client else "local"
    buckets = [(f"ip:{address}", 50), (f"user:{data.username}", 10)]
    # Failed requests must count even when the authentication transaction rolls back.
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM attempts WHERE started < now() - interval '5 minutes'"))
        for key, limit in buckets:
            count = conn.scalar(
                text("""
                INSERT INTO attempts(bucket) VALUES (:key)
                ON CONFLICT (bucket) DO UPDATE SET hits = attempts.hits + 1
                RETURNING hits
            """),
                {"key": key},
            )
            if count > limit:
                raise HTTPException(429, "Try again later", headers={"Retry-After": "300"})


def current(request: Request, db: DB) -> Account:
    token = request.cookies.get(cookie, "")
    row = (
        db.execute(
            text("""
        SELECT u.id, username, role, active FROM users u JOIN sessions s ON s.user_id=u.id
        WHERE s.digest=:key AND s.expires_at > now() AND active FOR SHARE OF u
    """),
            {"key": digest(token)},
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(401, "Session required")
    return Account.model_validate(row)


Actor = Annotated[Account, Depends(current)]


def admin(actor: Actor) -> Account:
    if actor.role != "admin":
        raise HTTPException(403, "Administrator required")
    return actor


Admin = Annotated[Account, Depends(admin)]


def create(db: Connection, data: Credentials, role: Role, actor: int | None) -> Account:
    row = (
        db.execute(
            text("""
        INSERT INTO users(username,password_hash,role) VALUES (:name,:secret,:role)
        ON CONFLICT (username) DO NOTHING RETURNING id,username,role,active
    """),
            dict(
                name=data.username,
                secret=passwords.hash(data.password.get_secret_value()),
                role=role,
            ),
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(409, "Username unavailable")
    account = Account.model_validate(row)
    audit(db, actor, "user.create", f"user/{account.id}")
    return account


# Throttle in its own committed transaction before claiming the request connection.
# Failed credentials must consume their quota even when the request rolls back.
def guarded_setup(data: Setup, request: Request) -> Setup:
    throttle(request, data)
    return data


def guarded_login(data: Credentials, request: Request) -> Credentials:
    throttle(request, data)
    return data


@router.post("/auth/setup", status_code=201)
def setup(data: Annotated[Setup, Depends(guarded_setup)], db: DB) -> Account:
    lock_setup(db)
    if not db.scalar(
        text("""
        DELETE FROM enrollment WHERE digest=:key AND expires_at>now()
        AND NOT EXISTS (SELECT FROM users) RETURNING singleton
    """),
        {"key": digest(data.token.get_secret_value())},
    ):
        raise HTTPException(403, "Enrollment unavailable")
    return create(db, data, "admin", None)


@router.post("/auth/login", response_model=None)
def login(
    data: Annotated[Credentials, Depends(guarded_login)],
    request: Request,
    response: Response,
    db: DB,
) -> Account | JSONResponse:
    row = (
        db.execute(
            text("""
        SELECT id,username,password_hash,role,active FROM users WHERE username=:name FOR SHARE
    """),
            {"name": data.username},
        )
        .mappings()
        .first()
    )
    try:
        passwords.verify(row["password_hash"] if row else dummy, data.password.get_secret_value())
    except VerifyMismatchError:
        row = None
    if not row or not row["active"]:
        audit(db, None, "login", "session", "denied")
        return JSONResponse({"detail": "Invalid credentials"}, status_code=401)
    user = Account.model_validate(dict(row))
    token = secrets.token_urlsafe(32)
    db.execute(
        text("DELETE FROM sessions WHERE expires_at<=now() OR digest=:old"),
        {"old": digest(request.cookies.get(cookie, ""))},
    )
    db.execute(
        text("""
        INSERT INTO sessions VALUES (:key,:uid,now()+interval '8 hours')
    """),
        {"key": digest(token), "uid": user.id},
    )
    audit(db, user.id, "login", "session")
    response.set_cookie(cookie, token, max_age=28800, httponly=True, samesite="strict", secure=True)
    return user


@router.get("/auth/enrollment")
def first_access(db: DB) -> dict[str, bool]:
    return {"required": not db.scalar(text("SELECT EXISTS (SELECT FROM users)"))}


@router.get("/auth/me")
def me(actor: Actor) -> Account:
    return actor


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: DB) -> None:
    db.execute(
        text("DELETE FROM sessions WHERE digest=:key"),
        {"key": digest(request.cookies.get(cookie, ""))},
    )
    response.delete_cookie(cookie, secure=True, httponly=True, samesite="strict")


@router.post("/users", status_code=201)
def add_user(data: NewUser, actor: Admin, db: DB) -> Account:
    return create(db, data, data.role, actor.id)


@router.get("/users")
def users(actor: Admin, db: DB) -> list[Account]:
    return [
        Account.model_validate(row)
        for row in db.execute(
            text("SELECT id,username,role,active FROM users ORDER BY id")
        ).mappings()
    ]


class Access(BaseModel):
    role: Role
    active: bool


@router.put("/users/{uid}/access")
def change_access(uid: int, data: Access, actor: Admin, db: DB) -> Account:
    if actor.id == uid:
        raise HTTPException(409, "Cannot change own access")
    row = (
        db.execute(
            text("""
        UPDATE users SET active=:active, role=:role WHERE id=:uid RETURNING id,username,role,active
    """),
            {"uid": uid, **data.model_dump()},
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(404, "User not found")
    revoke(uid, actor, db)
    audit(db, actor.id, "user.access", f"user/{uid}")
    return Account.model_validate(row)


@router.post("/users/{uid}/revoke", status_code=204)
def revoke(uid: int, actor: Admin, db: DB) -> None:
    if not db.scalar(text("SELECT id FROM users WHERE id=:uid FOR UPDATE"), {"uid": uid}):
        raise HTTPException(404, "User not found")
    db.execute(text("UPDATE users SET auth_version=auth_version+1 WHERE id=:uid"), {"uid": uid})
    db.execute(text("DELETE FROM sessions WHERE user_id=:uid"), {"uid": uid})
    audit(db, actor.id, "sessions.revoke", f"user/{uid}")

"""Staff permissions and credential handling for the web portals."""

import hashlib
import secrets
import time
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, Header, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import DbSession, verify_api_key
from app.config import get_settings
from app.db.models import PortalAccount, PortalSession

ROLES = {
    "admin": {
        "staff:manage",
        "applications:read",
        "applications:review",
        "decisions:read",
        "reports:read",
        "audit:read",
    },
    "reviewer": {"applications:read", "applications:review", "decisions:read"},
    "analyst": {"reports:read"},
    "auditor": {"applications:read", "audit:read", "reports:read"},
}

_passwords = PasswordHasher()
_dummy_password = _passwords.hash(secrets.token_urlsafe(32))
AuthHeader = Annotated[str | None, Header(alias="Authorization")]
KeyHeader = Annotated[str | None, Header(alias="X-API-Key")]


def password_hash(password: str) -> str:
    return _passwords.hash(password)


def authenticate(db: Session, username: str, password: str, *, staff: bool) -> PortalAccount:
    account = db.scalar(select(PortalAccount).where(PortalAccount.username == username))
    digest = account.password_hash if account else _dummy_password
    verified: bool
    try:
        verified = _passwords.verify(digest, password)
    except VerificationError:
        verified = False
    if not verified or not account or not account.active or (account.role in ROLES) != staff:
        raise HTTPException(401, "Invalid username or password")
    return account


def issue_staff_session(db: Session, account: PortalAccount) -> str:
    token = "tlp_" + secrets.token_urlsafe(32)
    now = int(time.time())
    db.execute(delete(PortalSession).where(PortalSession.expires_at <= now))
    db.add(
        PortalSession(digest=token_digest(token), account_id=account.id, expires_at=now + 8 * 3600)
    )
    db.commit()
    return token


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def get_staff(db: DbSession, auth: AuthHeader = None) -> PortalAccount:
    if auth and auth.startswith("Bearer tlp_"):
        session = db.get(PortalSession, token_digest(auth[7:]))
        if session and session.expires_at > time.time():
            account = db.get(PortalAccount, session.account_id)
            if account and account.active and account.role in ROLES:
                return account
    raise HTTPException(401, "Staff sign-in required")


Staff = Annotated[PortalAccount, Depends(get_staff)]


def require(account: PortalAccount, permission: str) -> None:
    if permission not in ROLES[account.role]:
        raise HTTPException(403, "Your role does not have this permission")


def decision_access(
    db: DbSession, authorization: AuthHeader = None, x_api_key: KeyHeader = None
) -> None:
    if authorization:
        require(get_staff(db, authorization), "decisions:read")
    else:
        verify_api_key(x_api_key)


def report_access(
    db: DbSession, authorization: AuthHeader = None, x_api_key: KeyHeader = None
) -> None:
    if authorization:
        require(get_staff(db, authorization), "reports:read")
    elif get_settings().DEMO_MODE or get_settings().API_KEYS.strip():
        verify_api_key(x_api_key)
    else:
        raise HTTPException(401, "Staff sign-in required")

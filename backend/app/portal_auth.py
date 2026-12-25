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
from app.db.models import Application, PortalAccount, PortalSession, User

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
    # Passwordless sample loan officer; see permissions() and demo_scope()
    "demo": {"applications:read", "applications:review"},
}
# The space keeps this out of reach of registration, staff creation and password sign-in
DEMO_STAFF_USERNAME = "demo officer"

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


def demo_staff_enabled() -> bool:
    return get_settings().DEMO_MODE or get_settings().DEMO_LOGINS


def permissions(account: PortalAccount) -> set[str]:
    """Portfolio pages open to the demo officer only when every record is synthetic."""
    if account.role == "demo" and get_settings().DEMO_MODE:
        return ROLES["demo"] | {"decisions:read", "reports:read"}
    return ROLES[account.role]


def is_sample_borrower(db: Session, user_id: str) -> bool:
    """A made-up borrower behind a one-click sample login, while those logins are on."""
    if not demo_staff_enabled():
        return False
    from app.demo_seed import demo_login_fingerprints

    user = db.get(User, user_id)
    return user is not None and user.phone_hash in demo_login_fingerprints()


def demo_scope(account: PortalAccount) -> list[str] | None:
    """User fingerprints a demo officer is limited to, or None for no limit.

    With DEMO_LOGINS the database may hold real borrowers, and anyone can open this role.
    """
    if account.role != "demo" or get_settings().DEMO_MODE:
        return None
    from app.demo_seed import demo_login_fingerprints

    return demo_login_fingerprints()


def visible_application(db: Session, account: PortalAccount, id: str) -> Application:
    application = db.get(Application, id)
    scope = demo_scope(account)
    if application is not None and scope is not None:
        owner = db.get(User, application.user_id)
        if owner is None or owner.phone_hash not in scope:
            application = None
    if application is None or application.status == "draft":
        raise HTTPException(404, "Application not found")
    return application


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
            if (
                account
                and account.active
                and account.role in ROLES
                and (account.role != "demo" or demo_staff_enabled())
            ):
                return account
    raise HTTPException(401, "Staff sign-in required")


Staff = Annotated[PortalAccount, Depends(get_staff)]


def require(account: PortalAccount, permission: str) -> None:
    if permission not in permissions(account):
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

"""Borrower sign-up and sign-in: password, then a code by email, then a fingerprint or face check.

The biometric check happens on the borrower's device, which then signs a one-time challenge. We
keep only the public key. Browsers use WebAuthn; the phone app uses a key in its secure hardware
that a fingerprint or face unlocks.
"""

import base64
import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Annotated, Any, Literal
from urllib.parse import urlsplit

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StringConstraints
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from webauthn import (
    base64url_to_bytes,
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import bytes_to_base64url
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    UserVerificationRequirement,
)

from app.api.deps import DbSession
from app.api.routers.portal import Login, Password, Profile, Username, borrower_session
from app.config import get_settings
from app.db.models import AuditLog, DeviceKey, PortalAccount, SignInStep, User
from app.mailer import MailError, send_mail
from app.portal_auth import authenticate, password_hash, token_digest
from app.security import sign

logger = logging.getLogger("trustledger.sign_in")
router = APIRouter(prefix="/portal/borrower", tags=["Borrower sign-in"])

CODE_SECONDS = 600
RESEND_SECONDS = 30
MAX_TRIES = 5
MAX_EMAILS_PER_HOUR = 6
HOUR = 3600

Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=254,
        pattern=r"^[^@\s<>,;\"]+@[^@\s<>,;\"]+\.[^@\s<>,;\"]+$",
    ),
]
Lang = Literal["bn", "en"]
Ticket = Annotated[str, StringConstraints(min_length=20, max_length=80)]


class SignUp(Profile):
    username: Username
    password: Password
    email: Email
    lang: Lang = "bn"


class SignIn(Login):
    # Only for accounts made before email codes existed
    email: Email | None = None
    lang: Lang = "bn"


class TicketOnly(BaseModel):
    ticket: Ticket


class Code(TicketOnly):
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{6}$")]


class AppProof(BaseModel):
    public_key: Annotated[str, StringConstraints(max_length=1000)]
    signature: Annotated[str, StringConstraints(max_length=400)]


class Biometric(TicketOnly):
    web: dict[str, Any] | None = None
    app: AppProof | None = None


MAIL = {
    "bn": (
        "আপনার ট্রাস্টলেজার কোড: {code}",
        "আপনার কোড {code}। এটি ১০ মিনিট কাজ করবে।\n\n"
        + "কোডটি কাউকে দেবেন না। ট্রাস্টলেজারের কেউ কখনও এটি চাইবে না। "
        + "আপনি সাইন ইন করতে না চাইলে এই ইমেইলটি বাদ দিন।\n",
    ),
    "en": (
        "Your TrustLedger code: {code}",
        "Your code is {code}. It works for 10 minutes.\n\n"
        + "Do not share it. Nobody from TrustLedger will ever ask for it. "
        + "If you did not try to sign in, ignore this email.\n",
    ),
}


def _hint(email: str) -> str:
    name, _, domain = email.partition("@")
    return f"{name[0]}•••@{domain}"


def _code_hash(digest: str, code: str) -> str:
    return sign(f"code.{digest}.{code}")


def _send_code(db: Session, step: SignInStep) -> None:
    code = f"{secrets.randbelow(10**6):06d}"
    step.code_hash = _code_hash(step.digest, code)
    step.sent_at = int(time.time())
    step.expires_at = step.sent_at + CODE_SECONDS
    subject, body = MAIL[step.lang]
    db.commit()  # release the lock before talking to the mail server
    try:
        send_mail(step.email, subject.format(code=code), body.format(code=code))
    except MailError as exc:
        raise HTTPException(503, "The code could not be sent") from exc


def _emails_last_hour(db: Session, email: str) -> int:
    sent = db.scalar(
        select(func.sum(SignInStep.sends)).where(
            SignInStep.email == email, SignInStep.created_at > int(time.time()) - HOUR
        )
    )
    return int(sent or 0)


def purge_old_steps(db: Session) -> None:
    """Unfinished sign-ups hold an email address, so they go after an hour."""
    db.execute(delete(SignInStep).where(SignInStep.created_at <= int(time.time()) - HOUR))
    db.commit()


def _open_step(
    db: Session,
    email: str,
    lang: str,
    account: PortalAccount | None,
    pending: dict[str, Any] | None = None,
) -> dict[str, Any]:
    purge_old_steps(db)
    if _emails_last_hour(db, email) >= MAX_EMAILS_PER_HOUR:
        raise HTTPException(429, "Too many codes. Try again in an hour")
    ticket = secrets.token_urlsafe(32)
    step = SignInStep(
        digest=token_digest(ticket),
        account_id=account.id if account else None,
        email=email,
        lang=lang,
        pending=pending,
        sends=1,
        created_at=int(time.time()),
    )
    db.add(step)
    _send_code(db, step)
    return {"step": "code", "ticket": ticket, "email": _hint(email)}


def _step(db: Session, ticket: str, *, verified: bool) -> SignInStep:
    step = db.get(SignInStep, token_digest(ticket))
    if step is None or step.expires_at <= time.time() or step.verified != verified:
        raise HTTPException(410, "This sign-in has expired. Start again")
    return step


def _real_accounts_only() -> None:
    if get_settings().DEMO_MODE:
        raise HTTPException(409, "Borrower accounts are available in the MVP environment")


@router.post("/register", include_in_schema=False)
@router.post("/login", include_in_schema=False)
def old_app() -> None:
    """App versions up to 1.4.0 signed in with a password alone."""
    raise HTTPException(426, "Update the TrustLedger app to sign in")


@router.post("/sign-up")
def sign_up(payload: SignUp, db: DbSession) -> dict[str, Any]:
    """Nothing is stored as an account until the code and the biometric check both succeed."""
    _real_accounts_only()
    for column, value, detail in (
        (PortalAccount.username, payload.username, "username_taken"),
        (PortalAccount.email, payload.email, "email_taken"),
    ):
        if db.scalar(select(PortalAccount.id).where(column == value)):
            raise HTTPException(409, detail)
    pending = {
        **payload.model_dump(include={"username", "gender", "region", "division"}),
        "password_hash": password_hash(payload.password),
    }
    return _open_step(db, payload.email, payload.lang, None, pending)


@router.post("/sign-in")
def sign_in(payload: SignIn, db: DbSession) -> dict[str, Any]:
    _real_accounts_only()
    account = authenticate(db, payload.username, payload.password, staff=False)
    if not account.user_id:
        raise HTTPException(401, "Invalid username or password")
    email = account.email or payload.email
    if email is None:
        return {"step": "email"}
    if not account.email and db.scalar(
        select(PortalAccount.id).where(PortalAccount.email == email)
    ):
        raise HTTPException(409, "email_taken")
    return _open_step(db, email, payload.lang, account)


@router.post("/code/resend")
def resend_code(payload: TicketOnly, db: DbSession) -> dict[str, str]:
    step = _step(db, payload.ticket, verified=False)
    if time.time() - step.sent_at < RESEND_SECONDS:
        raise HTTPException(429, "Wait a moment before asking for another code")
    if _emails_last_hour(db, step.email) >= MAX_EMAILS_PER_HOUR:
        raise HTTPException(429, "Too many codes. Try again in an hour")
    step.sends += 1  # wrong tries are kept, so a new code does not give more guesses
    _send_code(db, step)
    return {"step": "code"}


def _web_origin(request: Request) -> tuple[str, str]:
    """This site's own origin and host. A page on another site cannot use its keys."""
    origin = request.headers.get("origin", "")
    parts = urlsplit(origin)
    if not parts.hostname or parts.netloc != request.headers.get("host"):
        raise HTTPException(400, "Sign in from the TrustLedger website")
    return origin, parts.hostname


@router.post("/code")
def check_code(payload: Code, request: Request, db: DbSession) -> dict[str, Any]:
    step = _step(db, payload.ticket, verified=False)
    counted = db.execute(
        update(SignInStep)
        .where(SignInStep.digest == step.digest, SignInStep.tries < MAX_TRIES)
        .values(tries=SignInStep.tries + 1)
        .returning(SignInStep.digest)
    ).scalar_one_or_none()
    db.commit()
    if not counted:
        raise HTTPException(410, "Too many wrong codes. Start again")
    if not hmac.compare_digest(step.code_hash, _code_hash(step.digest, payload.code)):
        raise HTTPException(400, "wrong_code")
    step.verified = True
    step.challenge = secrets.token_urlsafe(32)
    step.expires_at = int(time.time()) + CODE_SECONDS
    keys = _keys(db, step)
    username = _username(db, step)
    db.commit()
    out: dict[str, Any] = {"step": "biometric", "challenge": step.challenge}
    if request.headers.get("origin"):
        _, host = _web_origin(request)
        known = [
            PublicKeyCredentialDescriptor(id=base64url_to_bytes(k.credential_id))
            for k in keys
            if k.kind == "web"
        ]
        challenge = base64url_to_bytes(step.challenge)
        need = UserVerificationRequirement.REQUIRED
        out["web_create"] = json.loads(
            options_to_json(
                generate_registration_options(
                    rp_id=host,
                    rp_name="TrustLedger",
                    user_id=hashlib.sha256(f"user.{username}".encode()).digest(),
                    user_name=username,
                    challenge=challenge,
                    authenticator_selection=AuthenticatorSelectionCriteria(user_verification=need),
                    exclude_credentials=known,
                )
            )
        )
        if known:
            out["web_get"] = json.loads(
                options_to_json(
                    generate_authentication_options(
                        rp_id=host,
                        challenge=challenge,
                        allow_credentials=known,
                        user_verification=need,
                    )
                )
            )
    return out


def _keys(db: Session, step: SignInStep) -> list[DeviceKey]:
    if not step.account_id:
        return []
    return list(db.scalars(select(DeviceKey).where(DeviceKey.account_id == step.account_id)))


def _username(db: Session, step: SignInStep) -> str:
    if step.pending:
        return str(step.pending["username"])
    account = db.get(PortalAccount, step.account_id)
    if account is None:
        raise HTTPException(410, "This sign-in has expired. Start again")
    return account.username


def _check_app(step: SignInStep, proof: AppProof, keys: list[DeviceKey]) -> DeviceKey:
    """The app's key only signs after a fingerprint or face match on the phone."""
    try:
        der = base64.b64decode(proof.public_key, validate=True)
        key = serialization.load_der_public_key(der)
        if not isinstance(key, ec.EllipticCurvePublicKey) or key.curve.name != "secp256r1":
            raise ValueError("unexpected key type")
        signature = base64.b64decode(proof.signature, validate=True)
        key.verify(signature, (step.challenge or "").encode(), ec.ECDSA(hashes.SHA256()))
    except (ValueError, InvalidSignature) as exc:
        raise HTTPException(400, "biometric_failed") from exc
    credential = bytes_to_base64url(hashlib.sha256(der).digest())
    found = next((k for k in keys if k.credential_id == credential), None)
    return found or DeviceKey(kind="app", credential_id=credential, public_key=proof.public_key)


def _check_web(
    step: SignInStep, credential: dict[str, Any], keys: list[DeviceKey], request: Request
) -> DeviceKey:
    origin, host = _web_origin(request)
    challenge = base64url_to_bytes(step.challenge or "")
    response = credential.get("response") or {}
    try:
        if "attestationObject" in response:
            # Security keys check a PIN, not a person's body
            if set(response.get("transports") or ["internal"]).isdisjoint({"internal", "hybrid"}):
                raise HTTPException(400, "biometric_failed")
            made = verify_registration_response(
                credential=credential,
                expected_challenge=challenge,
                expected_rp_id=host,
                expected_origin=origin,
                require_user_verification=True,
            )
            return DeviceKey(
                kind="web",
                credential_id=bytes_to_base64url(made.credential_id),
                public_key=bytes_to_base64url(made.credential_public_key),
                sign_count=made.sign_count,
            )
        key = next(
            k for k in keys if k.kind == "web" and k.credential_id == str(credential.get("id"))
        )
        used = verify_authentication_response(
            credential=credential,
            expected_challenge=challenge,
            expected_rp_id=host,
            expected_origin=origin,
            credential_public_key=base64url_to_bytes(key.public_key),
            credential_current_sign_count=key.sign_count,
            require_user_verification=True,
        )
        key.sign_count = used.new_sign_count
        return key
    except (WebAuthnException, StopIteration, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(400, "biometric_failed") from exc


@router.post("/biometric")
def check_biometric(payload: Biometric, request: Request, db: DbSession) -> dict[str, Any]:
    """The last step. Only now is there an account and a session."""
    step = _step(db, payload.ticket, verified=True)
    keys = _keys(db, step)
    if payload.app:
        key = _check_app(step, payload.app, keys)
    elif payload.web:
        key = _check_web(step, payload.web, keys, request)
    else:
        raise HTTPException(400, "biometric_failed")
    used = db.execute(
        delete(SignInStep).where(SignInStep.digest == step.digest).returning(SignInStep.digest)
    ).scalar_one_or_none()
    if not used:  # the same answer sent twice
        raise HTTPException(410, "This sign-in has expired. Start again")
    is_new = key not in keys
    try:
        if step.pending:
            values = dict(step.pending)
            user = User(
                phone_hash=secrets.token_hex(32),
                **{k: values[k] for k in ("gender", "region", "division")},
            )
            db.add(user)
            db.flush()
            account = PortalAccount(
                username=values["username"],
                password_hash=values["password_hash"],
                role="borrower",
                user_id=user.id,
                email=step.email,
            )
            db.add(account)
            db.flush()
        else:
            found = db.get(PortalAccount, step.account_id)
            if found is None or not found.active or not found.user_id:
                raise HTTPException(401, "Invalid username or password")
            account = found
            account.email = account.email or step.email
        key.account_id = account.id
        key.last_used_at = int(time.time())
        db.add(key)
        user_id = str(account.user_id)
        db.add(
            AuditLog(
                user_id=user_id,
                event="signed_in",
                entity_type="account",
                entity_id=account.id,
                details={"email_code": True, "biometric": key.kind, "new_device": is_new},
            )
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "username_taken") from exc
    return borrower_session(user_id)

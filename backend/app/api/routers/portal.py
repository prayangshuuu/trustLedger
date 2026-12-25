"""Borrower accounts and permissioned operations for staff."""

import secrets
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.sql.elements import ColumnElement

from app.api.deps import CurrentUserId, DbSession
from app.config import get_settings
from app.db.models import (
    Application,
    AuditLog,
    DecisionRecord,
    PortalAccount,
    PortalSession,
    User,
    iso_utc,
)
from app.llm.client import ai_available, uses_external_ai
from app.parsers.ocr import get_active_ocr_backend
from app.portal_auth import (
    DEMO_STAFF_USERNAME,
    ROLES,
    AuthHeader,
    Staff,
    authenticate,
    demo_scope,
    demo_staff_enabled,
    issue_staff_session,
    password_hash,
    permissions,
    require,
    token_digest,
    visible_application,
)
from app.security import issue_token
from app.web import android_apk

router = APIRouter(prefix="/portal", tags=["Web portals"])

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.@+-]{2,79}$"
    ),
]
Password = Annotated[str, StringConstraints(min_length=12, max_length=128)]
StaffRole = Literal["admin", "reviewer", "analyst", "auditor"]
Division = Literal[
    "Barishal", "Chattogram", "Dhaka", "Khulna", "Mymensingh", "Rajshahi", "Rangpur", "Sylhet"
]


class Login(BaseModel):
    username: Username
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class DemoLogin(BaseModel):
    persona: Literal["moon", "student", "homemaker", "newcomer"]


class Profile(BaseModel):
    gender: Literal["F", "M"]
    region: Literal["urban", "rural"]
    division: Division


class Register(Profile):
    username: Username
    password: Password


class StaffCreate(BaseModel):
    username: Username
    password: Password
    role: StaffRole


class StaffUpdate(BaseModel):
    role: StaffRole
    active: bool
    password: Password | None = None


class Draft(BaseModel):
    amount_bdt: int = Field(gt=0, le=500000)


class Review(BaseModel):
    outcome: Literal["in_review", "follow_up", "closed"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]


def _account_row(account: PortalAccount) -> dict[str, Any]:
    return {
        "id": account.id,
        "username": account.username,
        "role": account.role,
        "active": account.active,
    }


def _staff_payload(account: PortalAccount) -> dict[str, Any]:
    return {**_account_row(account), "permissions": sorted(permissions(account))}


def _borrower_session(user_id: str) -> dict[str, Any]:
    token, expires = issue_token(user_id)
    return {"user_id": user_id, "token": token, "expires_at": expires}


def _commit_account(db: DbSession) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "That username is already in use") from exc


@router.get("/config")
def portal_config() -> dict[str, bool | float | None]:
    demo = get_settings().DEMO_MODE
    live_ai = ai_available()
    return {
        "demo_mode": demo,
        "demo_logins": get_settings().DEMO_LOGINS and not demo,
        "demo_staff": demo_staff_enabled(),
        "android_app_mb": round(apk.stat().st_size / 1e6, 1) if (apk := android_apk()) else None,
        "bank_available": bool(get_settings().OBP_BASE_URL.strip()),
        "till_available": bool(get_settings().MPESA_BASE_URL.strip()),
        "ai_available": live_ai,
        "external_ai": live_ai and uses_external_ai(),
        "hosted_abroad": get_settings().HOSTED_ABROAD,
        "bhorsha_available": demo or live_ai,
        "ocr_available": demo
        or (live_ai and get_active_ocr_backend() not in {"mock", "unavailable"}),
    }


@router.post("/borrower/register", status_code=201)
def borrower_register(payload: Register, db: DbSession) -> dict[str, Any]:
    if get_settings().DEMO_MODE:
        raise HTTPException(409, "Borrower accounts are available in the MVP environment")
    user = User(
        phone_hash=secrets.token_hex(32),
        **payload.model_dump(include={"gender", "region", "division"}),
    )
    db.add(user)
    db.flush()
    db.add(
        PortalAccount(
            username=payload.username,
            password_hash=password_hash(payload.password),
            role="borrower",
            user_id=user.id,
        )
    )
    _commit_account(db)
    return _borrower_session(user.id)


@router.post("/borrower/login")
def borrower_login(payload: Login, db: DbSession) -> dict[str, Any]:
    if get_settings().DEMO_MODE:
        raise HTTPException(409, "Borrower accounts are available in the MVP environment")
    account = authenticate(db, payload.username, payload.password, staff=False)
    if not account.user_id:
        raise HTTPException(401, "Invalid username or password")
    return _borrower_session(account.user_id)


@router.post("/borrower/demo-login")
def borrower_demo_login(payload: DemoLogin, db: DbSession) -> dict[str, Any]:
    """Passwordless sign-in as a synthetic borrower, only when DEMO_LOGINS=true."""
    if get_settings().DEMO_MODE or not get_settings().DEMO_LOGINS:
        raise HTTPException(404, "Demo logins are not enabled")
    from app.demo_seed import demo_login_user, prepare_officer_demo

    prepare_officer_demo(db)  # now, so this visitor's application lands on top of the queue
    return _borrower_session(demo_login_user(db, payload.persona))


@router.put("/borrower/profile")
def update_profile(payload: Profile, user_id: CurrentUserId, db: DbSession) -> dict[str, Any]:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Borrower not found")
    for field, value in payload.model_dump().items():
        setattr(user, field, value)
    db.commit()
    return payload.model_dump()


@router.get("/borrower/profile")
def borrower_profile(user_id: CurrentUserId, db: DbSession) -> dict[str, str]:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Borrower not found")
    return {"gender": user.gender, "region": user.region, "division": user.division}


def _applications(
    db: DbSession,
    limit: int,
    offset: int,
    user_id: str | None = None,
    fingerprints: list[str] | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    statement = (
        select(Application, DecisionRecord)
        .outerjoin(DecisionRecord, DecisionRecord.application_id == Application.id)
        .order_by(Application.created_at.desc(), Application.id, DecisionRecord.created_at.desc())
    )
    if user_id is not None:
        statement = statement.where(Application.user_id == user_id)
    else:
        statement = statement.where(Application.status != "draft")
    if status is not None:
        statement = statement.where(Application.status == status)
    if fingerprints is not None:
        statement = statement.join(User, User.id == Application.user_id).where(
            User.phone_hash.in_(fingerprints)
        )
    return [
        {
            "id": application.id,
            "amount_bdt": application.amount_bdt,
            "status": application.status,
            "created_at": iso_utc(application.created_at),
            "decision_id": decision.id if decision else None,
            "score": decision.score if decision else None,
        }
        for application, decision in db.execute(statement.offset(offset).limit(limit))
    ]


@router.get("/borrower/applications")
def borrower_applications(
    user_id: CurrentUserId, db: DbSession, offset: Annotated[int, Query(ge=0)] = 0
) -> list[dict[str, Any]]:
    return _applications(db, 50, offset, user_id)


@router.post("/borrower/applications", status_code=201)
def create_draft(payload: Draft, user_id: CurrentUserId, db: DbSession) -> dict[str, Any]:
    if not db.get(User, user_id):
        raise HTTPException(404, "Borrower not found")
    draft = Application(user_id=user_id, status="draft", amount_bdt=payload.amount_bdt)
    db.add(draft)
    db.commit()
    return {"id": draft.id, "amount_bdt": draft.amount_bdt}


def _draft_filter(id: str, user_id: str) -> tuple[ColumnElement[bool], ...]:
    return (Application.id == id, Application.user_id == user_id, Application.status == "draft")


@router.put("/borrower/applications/{id}")
def update_draft(id: str, payload: Draft, user_id: CurrentUserId, db: DbSession) -> dict[str, Any]:
    updated = db.execute(
        update(Application)
        .where(*_draft_filter(id, user_id))
        .values(amount_bdt=payload.amount_bdt)
        .returning(Application.id)
    ).scalar_one_or_none()
    if not updated:
        raise HTTPException(404, "Editable draft not found")
    db.commit()
    return {"id": id, "amount_bdt": payload.amount_bdt}


@router.delete("/borrower/applications/{id}", status_code=204)
def delete_draft(id: str, user_id: CurrentUserId, db: DbSession) -> None:
    removed = db.execute(
        delete(Application).where(*_draft_filter(id, user_id)).returning(Application.id)
    ).scalar_one_or_none()
    if not removed:
        raise HTTPException(404, "Editable draft not found")
    db.commit()


@router.post("/borrower/applications/{id}/review-request")
def request_review(id: str, user_id: CurrentUserId, db: DbSession) -> dict[str, str]:
    """Ask a loan officer to look at a declined application. Asking twice changes nothing."""
    application = db.get(Application, id)
    if application is None or application.user_id != user_id:
        raise HTTPException(404, "Application not found")
    if application.status in ("rejected", "blocked"):
        application.status = "needs_review"
        db.add(
            AuditLog(
                user_id=user_id,
                event="review_requested",
                entity_type="application",
                entity_id=id,
                details={},
            )
        )
        db.commit()
    elif application.status != "needs_review":
        raise HTTPException(409, "Only a declined application can be sent to a loan officer")
    return {"status": application.status}


@router.post("/staff/login")
def staff_login(payload: Login, db: DbSession) -> dict[str, Any]:
    account = authenticate(db, payload.username, payload.password, staff=True)
    return {"token": issue_staff_session(db, account), "account": _staff_payload(account)}


@router.post("/staff/demo-login")
def staff_demo_login(db: DbSession) -> dict[str, Any]:
    """Passwordless sign-in as the sample loan officer, with DEMO_MODE or DEMO_LOGINS."""
    if not demo_staff_enabled():
        raise HTTPException(404, "Demo logins are not enabled")
    from app.demo_seed import prepare_officer_demo

    prepare_officer_demo(db)
    find = select(PortalAccount).where(PortalAccount.username == DEMO_STAFF_USERNAME)
    account = db.scalar(find)
    if account is None:
        account = PortalAccount(
            username=DEMO_STAFF_USERNAME,
            password_hash=password_hash(secrets.token_urlsafe(32)),
            role="demo",
        )
        db.add(account)
        try:
            db.commit()
        except IntegrityError:  # a simultaneous click created it first
            db.rollback()
            account = db.scalars(find).one()
    return {"token": issue_staff_session(db, account), "account": _staff_payload(account)}


@router.get("/staff/me")
def staff_me(actor: Staff) -> dict[str, Any]:
    return _staff_payload(actor)


@router.post("/staff/logout", status_code=204)
def staff_logout(actor: Staff, db: DbSession, auth: AuthHeader = None) -> None:
    if auth:
        db.execute(delete(PortalSession).where(PortalSession.digest == token_digest(auth[7:])))
        db.commit()


def _audit(
    db: DbSession,
    actor: Staff,
    event: str,
    entity: str,
    entity_id: str,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            event=event,
            entity_type=entity,
            entity_id=entity_id,
            details={
                "actor": actor.username,
                "portal": True,
                **(details or {}),
            },
        )
    )


@router.get("/staff/accounts")
def list_staff(actor: Staff, db: DbSession) -> list[dict[str, Any]]:
    require(actor, "staff:manage")
    return [
        _account_row(account)
        for account in db.scalars(
            select(PortalAccount)
            .where(PortalAccount.role.not_in(("borrower", "demo")))
            .order_by(PortalAccount.username)
        )
    ]


@router.post("/staff/accounts", status_code=201)
def create_staff(payload: StaffCreate, actor: Staff, db: DbSession) -> dict[str, Any]:
    require(actor, "staff:manage")
    if payload.role == "admin":
        raise HTTPException(403, "Provision administrators from the deployment shell")
    account = PortalAccount(
        username=payload.username, password_hash=password_hash(payload.password), role=payload.role
    )
    db.add(account)
    try:
        db.flush()
    except IntegrityError as exc:
        raise HTTPException(409, "That username is already in use") from exc
    _audit(db, actor, "staff_created", "staff_account", account.id, {"role": account.role})
    db.commit()
    return _account_row(account)


def _staff_target(id: str, actor: Staff, db: DbSession) -> PortalAccount:
    require(actor, "staff:manage")
    if id == actor.id:
        raise HTTPException(409, "Another administrator must make changes to your staff account")
    account = db.get(PortalAccount, id)
    if not account or account.role not in ROLES or account.role == "demo":
        raise HTTPException(404, "Staff account not found")
    return account


@router.put("/staff/accounts/{id}")
def update_staff(id: str, payload: StaffUpdate, actor: Staff, db: DbSession) -> dict[str, Any]:
    account = _staff_target(id, actor, db)
    if account.role == "admin" or payload.role == "admin":
        raise HTTPException(409, "Administrator credentials are managed by the deployment operator")
    account.role = payload.role
    account.active = payload.active
    if payload.password:
        account.password_hash = password_hash(payload.password)
    db.execute(delete(PortalSession).where(PortalSession.account_id == id))
    _audit(
        db,
        actor,
        "staff_updated",
        "staff_account",
        id,
        {"role": account.role, "active": account.active},
    )
    db.commit()
    return _account_row(account)


@router.delete("/staff/accounts/{id}", status_code=204)
def delete_staff(id: str, actor: Staff, db: DbSession) -> None:
    account = _staff_target(id, actor, db)
    if account.role == "admin":
        raise HTTPException(409, "Administrator credentials are managed by the deployment operator")
    _audit(db, actor, "staff_deleted", "staff_account", id, {"username": account.username})
    db.delete(account)
    db.commit()


@router.get("/staff/applications")
def staff_applications(
    actor: Staff,
    db: DbSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: Literal["needs_review"] | None = None,
) -> list[dict[str, Any]]:
    require(actor, "applications:read")
    return _applications(db, 50, offset, fingerprints=demo_scope(actor), status=status)


@router.get("/staff/applications/{id}/evidence")
def application_evidence(id: str, actor: Staff, db: DbSession) -> dict[str, Any]:
    """Shop and farm records behind the latest decision, for the reviewer to check."""
    require(actor, "applications:read")
    visible_application(db, actor, id)
    decision = db.scalars(
        select(DecisionRecord)
        .where(DecisionRecord.application_id == id)
        .order_by(DecisionRecord.created_at.desc())
    ).first()
    if decision is None:
        raise HTTPException(404, "This application has no decision")
    entry = db.scalars(
        select(AuditLog).where(
            AuditLog.entity_type == "decision", AuditLog.entity_id == decision.id
        )
    ).first()
    details = entry.details if entry else {}
    insights = details.get("insights") or {}
    return {
        "business": insights.get("business"),
        "farm": insights.get("farm"),
        "self_declared_income": bool(insights.get("self_declared_income")),
        "second_opinion": details.get("second_opinion"),
        "borrower_asked": db.scalars(
            select(AuditLog.id).where(
                AuditLog.event == "review_requested", AuditLog.entity_id == id
            )
        ).first()
        is not None,
    }


@router.get("/staff/applications/{id}/reviews")
def application_reviews(id: str, actor: Staff, db: DbSession) -> list[dict[str, Any]]:
    require(actor, "applications:read")
    visible_application(db, actor, id)
    return [
        _event(entry)
        for entry in db.scalars(
            select(AuditLog)
            .where(AuditLog.event == "application_reviewed", AuditLog.entity_id == id)
            .order_by(AuditLog.created_at.desc())
            .limit(100)
        )
    ]


@router.post("/staff/applications/{id}/reviews", status_code=201)
def review_application(id: str, payload: Review, actor: Staff, db: DbSession) -> dict[str, str]:
    require(actor, "applications:review")
    application = visible_application(db, actor, id)
    db.add(
        AuditLog(
            event="application_reviewed",
            entity_type="application",
            entity_id=id,
            user_id=application.user_id,
            details={"actor": actor.username, **payload.model_dump()},
        )
    )
    db.commit()
    return {"status": "recorded"}


def _event(entry: AuditLog) -> dict[str, Any]:
    return {
        "id": entry.id,
        "event": entry.event,
        "entity_id": entry.entity_id,
        "created_at": iso_utc(entry.created_at),
        "details": entry.details,
    }


@router.get("/staff/audit")
def staff_audit(
    actor: Staff, db: DbSession, offset: Annotated[int, Query(ge=0)] = 0
) -> list[dict[str, Any]]:
    require(actor, "audit:read")
    return [
        _event(entry)
        for entry in db.scalars(
            select(AuditLog)
            .where(
                AuditLog.event.in_(
                    (
                        "staff_created",
                        "staff_updated",
                        "staff_deleted",
                        "application_reviewed",
                        "ai_brief_generated",
                    )
                )
            )
            .order_by(AuditLog.created_at.desc(), AuditLog.id)
            .offset(offset)
            .limit(50)
        )
    ]

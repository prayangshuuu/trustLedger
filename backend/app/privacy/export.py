"""Everything we hold about one borrower, for their own copy (the right to access)."""

from typing import Any

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import (
    Application,
    AuditLog,
    BhorshaSession,
    Consent,
    DecisionRecord,
    DeviceKey,
    DocumentRecord,
    FeatureSnapshot,
    PortalAccount,
    Repayment,
    User,
    get_utc_now,
    iso_utc,
)

# Internal pointers that mean nothing to the borrower
HIDDEN = {"user_id", "phone_hash", "storage_key"}
TABLES: dict[str, type[Base]] = {
    "consents": Consent,
    "habits": FeatureSnapshot,
    "applications": Application,
    "decisions": DecisionRecord,
    "documents": DocumentRecord,
    "bhorsha_chats": BhorshaSession,
    "activity": AuditLog,
}


def _row(record: Base) -> dict[str, Any]:
    values = {c.key: getattr(record, c.key) for c in inspect(type(record)).column_attrs}
    return {
        key: iso_utc(value) if hasattr(value, "isoformat") else value
        for key, value in values.items()
        if key not in HIDDEN
    }


def export_user_data(db: Session, user_id: str) -> dict[str, Any] | None:
    user = db.get(User, user_id)
    if user is None:
        return None
    out: dict[str, Any] = {"exported_at": iso_utc(get_utc_now()), "profile": _row(user)}
    for name, model in TABLES.items():
        owner = model.user_id  # type: ignore[attr-defined]
        out[name] = [_row(r) for r in db.scalars(select(model).where(owner == user_id))]
    account = db.scalar(select(PortalAccount).where(PortalAccount.user_id == user_id))
    if account:
        keys = db.scalars(select(DeviceKey).where(DeviceKey.account_id == account.id))
        out["account"] = {
            "username": account.username,
            "email": account.email,
            "devices": [{"kind": k.kind, "last_used_at": k.last_used_at} for k in keys],
        }
    out["repayments"] = [
        _row(r)
        for r in db.scalars(
            select(Repayment)
            .join(Application, Application.id == Repayment.application_id)
            .where(Application.user_id == user_id)
        )
    ]
    return out

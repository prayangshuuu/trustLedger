"""Reads a borrower's bank account through an Open Bank Project API.

The borrower's own access token is used for one request and never stored or logged. Descriptions
and other people's names are used to classify a payment and then dropped.
"""

import hashlib
import re
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from pydantic import BaseModel

from app.config import get_settings
from app.core.fx import to_bdt
from app.parsers.sms import Transaction, TransactionType, find_date

ID_RE = r"^[A-Za-z0-9._-]{1,128}$"
MAX_TRANSACTIONS = 500
KINDS: tuple[tuple[TransactionType, str], ...] = (
    ("recharge", r"airtime|recharge|top.?up"),
    ("bill", r"electric|\bgas\b|water|utility|\bbill\b|desco|dpdc|wasa|kplc"),
    ("savings", r"saving|deposit scheme|\bdps\b"),
    ("remittance", r"remittance|western union|moneygram"),
)


class OpenBankError(RuntimeError):
    """The bank could not be reached or its reply was unusable."""


class OpenBankAuthError(OpenBankError):
    """The bank refused the borrower's token or account."""


def _transaction(raw: dict[str, Any], account: str) -> Transaction | None:
    details = raw["details"]
    value = details["value"]
    amount = float(value["amount"])
    when = find_date(str(details.get("completed") or details.get("posted") or ""))
    if amount == 0 or when is None:
        return None
    text = f"{details.get('type') or ''} {details.get('description') or ''}"
    kind: TransactionType = "income" if amount > 0 else "transfer"
    for name, pattern in KINDS:
        if re.search(pattern, text, re.IGNORECASE) and (name == "remittance") == (amount > 0):
            kind = name
            break
    fingerprint = hashlib.sha256(f"{account}:{raw['id']}".encode()).hexdigest()
    return Transaction(
        date=when,
        amount_bdt=to_bdt(abs(amount), str(value["currency"])),
        direction="in" if amount > 0 else "out",
        type=kind,
        counterparty="Bank",
        txn_id=fingerprint[:20],
        raw_hash=fingerprint,
    )


class BankAccount(BaseModel):
    bank_id: str
    account_id: str
    label: str


def _get(path: str, token: str, params: dict[str, str | int] | None = None) -> Any:
    base = get_settings().OBP_BASE_URL.rstrip("/")
    if not base:
        raise OpenBankError("Open banking is not configured")
    try:
        r = httpx.get(
            f"{base}/obp/v5.1.0/my/{path}",
            headers={"DirectLogin": f"token={token}"},
            params=params,
            timeout=30,
        )
    except httpx.HTTPError as e:
        raise OpenBankError("The bank could not be reached") from e
    if r.status_code in (400, 401, 403, 404):
        raise OpenBankAuthError("The bank did not accept this login or account")
    if r.status_code != 200:
        raise OpenBankError(f"The bank replied with status {r.status_code}")
    try:
        return r.json()
    except ValueError as e:
        raise OpenBankError("The bank's reply could not be read") from e


def fetch_accounts(token: str) -> list[BankAccount]:
    body = _get("accounts", token)
    try:
        return [
            BankAccount(
                bank_id=a["bank_id"],
                account_id=a["id"],
                label=str(a.get("label") or a["id"])[:80],
            )
            for a in body["accounts"]
            if re.fullmatch(ID_RE, a["bank_id"]) and re.fullmatch(ID_RE, a["id"])
        ]
    except (AttributeError, KeyError, TypeError, ValueError) as e:
        raise OpenBankError("The bank's account list could not be read") from e


def sample_transactions() -> list[Transaction]:
    """Six months of a made-up account in Open Bank Project format, for demo borrowers."""
    now = datetime.now(UTC)
    monthly = [
        (3, "16500.00", "Salary"),
        (6, "-1150.00", "DESCO electricity bill"),
        (9, "-200.00", "Mobile recharge"),
        (12, "-1000.00", "DPS deposit scheme"),
        (17, "-3200.00", "Card payment, grocery"),
        (22, "-200.00", "Mobile recharge"),
    ]
    rows = [
        {
            "id": f"{month}-{day}",
            "details": {
                "type": "SAMPLE",
                "description": text,
                "completed": (now - timedelta(days=30 * month + 30 - day)).isoformat(),
                "value": {"currency": "BDT", "amount": amount},
            },
        }
        for month in range(6)
        for day, amount, text in monthly
    ]
    return [t for t in (_transaction(row, "sample") for row in rows) if t]


def fetch_transactions(bank_id: str, account_id: str, token: str) -> list[Transaction]:
    if not (re.fullmatch(ID_RE, bank_id) and re.fullmatch(ID_RE, account_id)):
        raise ValueError("Bank or account id is not valid")
    body = _get(
        f"banks/{bank_id}/accounts/{account_id}/transactions",
        token,
        {"limit": MAX_TRANSACTIONS, "sort_direction": "DESC"},
    )
    try:
        found = [_transaction(t, f"{bank_id}/{account_id}") for t in body["transactions"]]
    except (KeyError, TypeError, ValueError) as e:
        raise OpenBankError(f"The bank's records could not be read: {type(e).__name__}") from e
    return [t for t in found if t]

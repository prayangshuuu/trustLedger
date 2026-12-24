"""Reads a borrower's bank account through an Open Bank Project API.

The borrower's own access token is used for one request and never stored or logged. Descriptions
and other people's names are used to classify a payment and then dropped.
"""

import hashlib
import re
from typing import Any

import httpx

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


def fetch_transactions(bank_id: str, account_id: str, token: str) -> list[Transaction]:
    base = get_settings().OBP_BASE_URL.rstrip("/")
    if not base:
        raise OpenBankError("Open banking is not configured")
    if not (re.fullmatch(ID_RE, bank_id) and re.fullmatch(ID_RE, account_id)):
        raise ValueError("Bank or account id is not valid")
    try:
        r = httpx.get(
            f"{base}/obp/v5.1.0/my/banks/{bank_id}/accounts/{account_id}/transactions",
            headers={"DirectLogin": f"token={token}"},
            params={"limit": MAX_TRANSACTIONS, "sort_direction": "DESC"},
            timeout=30,
        )
    except httpx.HTTPError as e:
        raise OpenBankError("The bank could not be reached") from e
    if r.status_code in (400, 401, 403, 404):
        raise OpenBankAuthError("The bank did not accept this login or account")
    if r.status_code != 200:
        raise OpenBankError(f"The bank replied with status {r.status_code}")
    try:
        found = [_transaction(t, f"{bank_id}/{account_id}") for t in r.json()["transactions"]]
    except (KeyError, TypeError, ValueError) as e:
        raise OpenBankError(f"The bank's records could not be read: {type(e).__name__}") from e
    return [t for t in found if t]

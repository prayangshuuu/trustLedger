"""Reads customer payments to a shop's M-Pesa till or paybill (Safaricom Pull Transactions API).

Safaricom returns the last 48 hours only. The shop's own access token is used for one import and
never stored or logged. Customer names and phone numbers are dropped.
"""

import hashlib
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import httpx

from app.config import get_settings
from app.connectors.open_bank import OpenBankAuthError, OpenBankError
from app.core.fx import to_bdt
from app.parsers.sms import CUSTOMER_PAYMENT, Transaction, find_date

NAIROBI = timezone(timedelta(hours=3))
PAGE = 100
MAX_PAGES = 10


def _payment(raw: dict[str, Any]) -> Transaction | None:
    amount = float(raw["amount"])
    when = find_date(str(raw["trxDate"]))
    receipt = str(raw["transactionId"]).strip().upper()
    if amount <= 0 or when is None or not receipt:
        return None
    return Transaction(
        date=when,
        amount_bdt=to_bdt(amount, "KES"),
        direction="in",
        type="income",
        counterparty=CUSTOMER_PAYMENT,
        txn_id=receipt[:40],  # same receipt as in the SMS, so one sale is not counted twice
        raw_hash=hashlib.sha256(f"mpesa:{receipt}".encode()).hexdigest(),
    )


def _page(base: str, body: dict[str, str], token: str) -> list[dict[str, Any]]:
    try:
        r = httpx.post(
            f"{base}/pulltransactions/v1/query",
            headers={"Authorization": f"Bearer {token}"},
            json=body,
            timeout=30,
        )
    except httpx.HTTPError as e:
        raise OpenBankError("M-Pesa could not be reached") from e
    if r.status_code in (400, 401, 403, 404):
        raise OpenBankAuthError("M-Pesa did not accept this token or till number")
    if r.status_code != 200:
        raise OpenBankError(f"M-Pesa replied with status {r.status_code}")
    try:
        reply = r.json()
        code = str(reply["ResponseCode"])
        if code == "1001":  # no payments in this period
            return []
        if code != "1000":
            raise OpenBankError("M-Pesa could not list the payments")
        return [row for group in reply["Response"] for row in group]
    except (AttributeError, KeyError, TypeError, ValueError) as e:
        raise OpenBankError("The M-Pesa reply could not be read") from e


def fetch_till_payments(short_code: str, token: str) -> list[Transaction]:
    base = get_settings().MPESA_BASE_URL.rstrip("/")
    if not base:
        raise OpenBankError("M-Pesa till import is not configured")
    end = datetime.now(NAIROBI)
    found: dict[str | None, Transaction] = {}
    for page in range(MAX_PAGES):
        rows = _page(
            base,
            {
                "ShortCode": short_code,
                "StartDate": f"{end - timedelta(hours=48):%Y-%m-%d %H:%M:%S}",
                "EndDate": f"{end:%Y-%m-%d %H:%M:%S}",
                "OffSetValue": str(page * PAGE),
            },
            token,
        )
        try:
            payments = [p for p in map(_payment, rows) if p]
        except (KeyError, TypeError, ValueError) as e:
            raise OpenBankError("The M-Pesa payments could not be read") from e
        found.update({p.txn_id: p for p in payments})
        if len(rows) < PAGE:
            break
    return list(found.values())


def sample_payments() -> list[Transaction]:
    """Two days of a made-up till in Safaricom's format, for demo borrowers."""
    now = datetime.now(UTC)
    amounts = (350, 120, 890, 240, 1500, 460, 75, 620, 310, 980, 150, 540)
    rows = [
        {
            "transactionId": f"SAMPLE{i:04d}",
            "trxDate": f"{now - timedelta(hours=4 * i + 1):%Y-%m-%dT%H:%M:%SZ}",
            "amount": f"{amount}.00",
        }
        for i, amount in enumerate(amounts)
    ]
    return [p for p in map(_payment, rows) if p]

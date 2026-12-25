"""Reads the PDF statement the bKash app gives a customer ("Customer App Statement").

bKash has no API for a customer's history, so the statement is the way to bring in months of it at
once. The file and its password are used in memory for one request. Names, phone numbers and the
account number are dropped; shops and billers keep their name, as they do for SMS.

Layout of the table: Date, Transaction Type, Transaction Details, Out, In, Charge/Fee, Balance. The
amounts are right-aligned, so the end of a number tells its column. Every row is then checked against
the running balance, which catches both misread columns and edited files.
"""

import hashlib
import io
import itertools
import re
from datetime import datetime, timedelta, timezone

import pypdf
from pypdf.errors import PyPdfError

from app.parsers.sms import (
    CASH_OUT,
    CUSTOMER_PAYMENT,
    SHOP_PAYMENT,
    Transaction,
    TransactionDirection,
    TransactionType,
)

DHAKA = timezone(timedelta(hours=6))
MAX_PAGES = 200
COLUMNS = ("Out", "In", "Charge/Fee", "Balance")

_HEADER_RE = re.compile(r"\bOut\b.*\bIn\b.*\bBalance\b")
_DATE_RE = re.compile(r"^\s*(\d{1,2}-[A-Za-z]{3}-\d{2,4})\b")
_TIME_RE = re.compile(r"^\s*(\d{1,2}:\d{2}:\d{2}\s*[AP]M)\b", re.IGNORECASE)
_AMOUNT_RE = re.compile(r"(?<![\w.,-])-?\d[\d,]*\.\d{2}(?![\w.])")
_TRX_RE = re.compile(r"TRX\s*ID:\s*([A-Z0-9]{6,20})", re.IGNORECASE)
_FOOTER_RE = re.compile(
    r"^\s*(?:Page \d+ of \d+|End of Statement|This is a computer|Thank you for|For any queries|Call: )"
)

# First match wins. None: not the borrower's income or spending, so the row is left out
_KINDS: tuple[tuple[str, tuple[TransactionType, str | None] | None], ...] = (
    (r"loan|revers|refund", None),
    (r"remittance", ("remittance", "Foreign Remittance")),
    (r"saving|\bdps\b|deposit scheme", ("savings", "Savings")),
    (r"recharge", ("recharge", "Mobile Recharge")),
    (r"pay ?bill|bill pay", ("bill", None)),
    (r"send money", ("transfer", "Receiver")),
    (r"cash out", ("transfer", CASH_OUT)),
    (r"cash ?back|interest|reward|bonus", ("other", "bKash")),
    (r"cash in|add money", ("income", "Cash In")),
    (r"received|salary|disbursement", ("income", "Money Received")),
    (r"payment", ("transfer", SHOP_PAYMENT)),
)


class StatementError(ValueError):
    """The file is not a statement this can read."""


class StatementPasswordError(StatementError):
    """The PDF is locked and the password is missing or wrong."""


def _pages(data: bytes, password: str) -> list[str]:
    try:
        reader = pypdf.PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(password):
            raise StatementPasswordError("The password does not open this statement")
        if len(reader.pages) > MAX_PAGES:
            raise StatementError("The statement has too many pages")
        return [page.extract_text(extraction_mode="layout") for page in reader.pages]
    except StatementError:
        raise
    except (PyPdfError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        raise StatementError("The PDF could not be opened") from e


class _Row:
    def __init__(self, date: str, text: str) -> None:
        self.date = date
        self.time = ""
        self.text = text
        self.amounts: dict[str, float] = {}


def _rows(pages: list[str]) -> list[_Row]:
    rows: list[_Row] = []
    for page in pages:
        ends: dict[str, int] = {}
        for line in page.splitlines():
            if _HEADER_RE.search(line):
                ends = {c: m.end() for c in COLUMNS if (m := re.search(rf"\b{c}\b", line))}
                continue
            if not ends or _FOOTER_RE.search(line):
                continue
            found = list(_AMOUNT_RE.finditer(line))
            words = line[: found[0].start()] if found else line
            if start := _DATE_RE.match(line):
                rows.append(_Row(start[1], words[start.end() :]))
            elif not rows:
                continue
            else:
                if clock := _TIME_RE.match(line):
                    rows[-1].time = clock[1]
                    words = words[clock.end() :]
                rows[-1].text += " " + words
            for number in found:
                column = min(ends, key=lambda c: abs(ends[c] - number.end()))
                rows[-1].amounts.setdefault(column, float(number[0].replace(",", "")))
    return rows


def _when(row: _Row) -> datetime | None:
    day = re.sub(r"-(\d{2})$", r"-20\1", row.date)
    clock = re.sub(r"\s+", "", row.time).upper() or "12:00:00PM"
    try:
        return datetime.strptime(f"{day} {clock}", "%d-%b-%Y %I:%M:%S%p").replace(tzinfo=DHAKA)
    except ValueError:
        return None


def _change(row: _Row) -> float:
    a = row.amounts
    return a.get("In", 0.0) - a.get("Out", 0.0) - abs(a.get("Charge/Fee", 0.0))


def _unexplained(rows: list[_Row]) -> set[int]:
    """Rows whose balance does not follow from the row before, in whichever order is printed."""

    def broken(ordered: list[int]) -> set[int]:
        bad = set()
        for before, now in itertools.pairwise(ordered):
            step = rows[now].amounts["Balance"] - rows[before].amounts["Balance"]
            if abs(step - _change(rows[now])) > 0.02:
                bad.add(now)
        return bad

    order = [i for i, row in enumerate(rows) if "Balance" in row.amounts]
    missing = set(range(len(rows))) - set(order)
    return missing | min(broken(order), broken(order[::-1]), key=len)


def _transaction(row: _Row, doubtful: bool) -> Transaction | None:
    when = _when(row)
    money_in, money_out = row.amounts.get("In", 0.0), row.amounts.get("Out", 0.0)
    amount = money_in or money_out
    text = re.sub(r"\s+", " ", row.text).strip()
    if when is None or amount <= 0:
        return None
    direction: TransactionDirection = "in" if money_in else "out"
    # The type comes first and the details after it; details may name a shop called "Loan ..."
    label = re.split(r"\s*(?:TRX\s*ID:|/|\d)", text, maxsplit=1)[0]
    kind: tuple[TransactionType, str | None] | None = ("other", None)
    for pattern, meaning in _KINDS:
        if re.search(pattern, label, re.IGNORECASE):
            kind = meaning
            break
    if kind is None:
        return None
    category, party = kind
    if party == SHOP_PAYMENT and direction == "in":
        category, party = "income", CUSTOMER_PAYMENT  # a merchant's own statement
    elif category in ("transfer", "bill", "recharge", "savings") and direction == "in":
        category = "other"  # money coming back
    elif category == "income" and direction == "out":
        category = "other"
    if category == "bill" or party == SHOP_PAYMENT:
        name = re.sub(r"^.*?(?:pay ?bill|bill pay\w*|payment)\s*", "", label, flags=re.IGNORECASE)
        name = re.sub(r"-[A-Z]{2}\w*$", "", name).strip(" -")
        party = (f"{SHOP_PAYMENT}: {name}" if party else name) if name else party or "Utility Bill"
    trx = _TRX_RE.search(text)
    trx_id = trx[1].upper() if trx else None
    source = trx_id or f"{when.isoformat()}:{direction}:{amount}:{row.amounts.get('Balance')}"
    return Transaction(
        date=when,
        amount_bdt=amount,
        direction=direction,
        type=category,
        counterparty=party,
        txn_id=trx_id,
        raw_hash=hashlib.sha256(f"bkash:{source}".encode()).hexdigest(),
        confidence=0.6 if doubtful else 0.98,
    )


def parse_statement(data: bytes, password: str = "") -> list[Transaction]:
    """Transactions in the statement, oldest first."""
    if not data.startswith(b"%PDF"):
        raise StatementError("The statement must be the PDF from bKash")
    rows = _rows(_pages(data, password))
    if not rows:
        raise StatementError("No bKash transactions were found in this PDF")
    doubtful = _unexplained(rows)
    if len(doubtful) > max(1, len(rows) // 20):
        raise StatementError("The balances in this statement do not add up")
    found = [t for i, row in enumerate(rows) if (t := _transaction(row, i in doubtful))]
    unique = {t.raw_hash: t for t in found}
    return sorted(unique.values(), key=lambda t: t.date)

"""Reads the PDF statement a mobile wallet gives its customer (bKash, Nagad and similar).

The wallets have no API for a customer's history, so the statement is the way to bring in months of
it at once. The file and its password are used in memory for one request. Names, phone numbers and
the account number are dropped; shops and billers keep their name, as they do for SMS.

bKash's table is known: Date, Transaction Type, Transaction Details, Out, In, Charge/Fee, Balance.
Nagad does not publish its layout, so any other table is read by its column headings. Every row is
then checked against the running balance, which catches misread columns and edited files: a layout
this cannot read is refused instead of turning into a wrong score.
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
    find_date,
)

DHAKA = timezone(timedelta(hours=6))
_LAST = datetime.max.replace(tzinfo=DHAKA)
MAX_PAGES = 200
COLUMNS = ("Out", "In", "Charge/Fee", "Balance")

# Headings other wallets use, by what the column holds. Longer names come first
_HEADINGS: dict[str, str] = {
    "date": r"(?:txn|trx|transaction)?\s*date(?:\s*(?:&|and|/)?\s*time)?",
    "time": r"(?:(?:txn|trx|transaction)\s*)?time",
    "id": r"(?:txn|trx|transaction)\s*(?:id|no\.?|number)|trxid|txnid",
    "kind": r"(?:txn|trx|transaction)\s*type|type|service|particulars?|description|narration",
    "party": r"(?:txn|trx|transaction)\s*(?:with|details?)|details?|counter\s*party|account",
    "skip": r"channel|status|reference|remarks?|sl\.?(?:\s*no\.?)?|serial(?:\s*no\.?)?",
    "side": r"dr\.?\s*/\s*cr\.?|debit\s*/\s*credit",
    "Out": r"(?:debit|withdrawal|paid out|money out|out|dr)(?:\s*(?:amount|\((?:tk|bdt)\.?\)))?",
    "In": r"(?:credit|deposit|paid in|money in|in|cr)(?:\s*(?:amount|\((?:tk|bdt)\.?\)))?",
    "Charge/Fee": r"(?:charge|fee|charges|fees|service charge|charge\s*/\s*fee)(?:\s*\((?:tk|bdt)\.?\))?",
    "amount": r"(?:txn |transaction )?amount(?:\s*\(?(?:tk|bdt)\.?\)?)?",
    "Balance": r"(?:closing |available |running )?balance(?:\s*\(?(?:tk|bdt)\.?\)?)?",
}
_INCOMING_RE = re.compile(
    r"cash in|received|add money|remittance|salary|disbursement|cash ?back|reward|bonus",
    re.IGNORECASE,
)
_MONEY = ("Out", "In", "Charge/Fee", "amount", "Balance")
_NUMBER_RE = re.compile(
    r"[+-]?\s?(?:(?:Tk|BDT)\.?\s?|৳\s?)?[+-]?\d[\d,]*(?:\.\d{1,2})?", re.IGNORECASE
)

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
    (r"recharge|top ?-?up", ("recharge", "Mobile Recharge")),
    (r"pay ?bill|bill pay|utility", ("bill", None)),
    (r"send money|money sent|p2p|fund transfer", ("transfer", "Receiver")),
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
        self.details = ""  # other wallets print these apart from the type
        self.trx = ""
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
        pass
    found = find_date(f"{row.date} {row.time}".strip())
    return found.replace(tzinfo=DHAKA) if found else None


def _change(row: _Row) -> float:
    a = row.amounts
    return a.get("In", 0.0) - a.get("Out", 0.0) - abs(a.get("Charge/Fee", 0.0))


def _check(rows: list[_Row], pages: list[str]) -> tuple[set[int], int | None]:
    """Rows the running balance does not support, and the oldest row if nothing proves it."""

    def broken(ordered: list[int]) -> set[int]:
        bad = set()
        for before, now in itertools.pairwise(ordered):
            step = rows[now].amounts["Balance"] - rows[before].amounts["Balance"]
            if abs(step - _change(rows[now])) > 0.02:
                bad.add(now)
        return bad

    order = [i for i, row in enumerate(rows) if "Balance" in row.amounts]
    if not order:
        return set(range(len(rows))), None
    order = min(order, order[::-1], key=lambda o: len(broken(o)))
    bad = (set(range(len(rows))) - set(order)) | broken(order)
    first = rows[order[0]]
    printed = re.search(r"opening balance\W{0,40}?([\d,]+\.\d{2})", "\n".join(pages), re.IGNORECASE)
    if printed is None:
        return bad, order[0]
    opening = float(printed[1].replace(",", ""))
    if abs(opening + _change(first) - first.amounts["Balance"]) > 0.02:
        bad.add(order[0])
    return bad, None


def _transaction(row: _Row, doubtful: bool) -> Transaction | None:
    when = _when(row)
    money_in, money_out = row.amounts.get("In", 0.0), row.amounts.get("Out", 0.0)
    amount = money_in or money_out
    text = re.sub(r"\s+", " ", row.text).strip()
    if when is None or amount <= 0:
        return None
    direction: TransactionDirection = "in" if money_in else "out"
    # The type comes first and the details after it; details may name a shop called "Loan ..."
    own_columns = row.details or row.trx
    label = text if own_columns else re.split(r"\s*(?:TRX\s*ID:|/|\d)", text, maxsplit=1)[0]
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
    elif party == "Receiver" and direction == "in":
        category, party = "income", "Money Received"  # Nagad calls both ends the same
    elif category in ("transfer", "bill", "recharge", "savings") and direction == "in":
        category = "other"  # money coming back
    elif category == "income" and direction == "out":
        category = "other"
    if category == "bill" or party == SHOP_PAYMENT:
        name = re.sub(r"^.*?(?:pay ?bill|bill pay\w*|payment)\s*", "", label, flags=re.IGNORECASE)
        name = re.sub(r"-[A-Z]{2}\w*$", "", name).strip(" -")
        if not name and re.search(r"[A-Za-z]{3}", row.details):
            name = re.sub(r"\+?\d[\d\s*Xx-]{5,}", "", row.details).strip(" -/,")
        party = (f"{SHOP_PAYMENT}: {name}" if party else name) if name else party or "Utility Bill"
    trx = _TRX_RE.search(text)
    trx_id = trx[1].upper() if trx else row.trx.upper() or None
    source = trx_id or f"{when.isoformat()}:{direction}:{amount}:{row.amounts.get('Balance')}"
    return Transaction(
        date=when,
        amount_bdt=amount,
        direction=direction,
        type=category,
        counterparty=party,
        txn_id=trx_id,
        raw_hash=hashlib.sha256(f"wallet:{source}".encode()).hexdigest(),
        confidence=0.6 if doubtful else 0.98,
    )


def _cells(line: str) -> list[tuple[int, int, str]]:
    """Start, end and text of the pieces of a line; two spaces or more part them."""
    return [(m.start(), m.end(), m[0]) for m in re.finditer(r"\S+(?: \S+)*", line)]


def _headings(line: str) -> list[tuple[int, int, str]]:
    """The columns of a table heading, or nothing when the line is not one."""
    found = []
    for start, end, text in _cells(line):
        name = next((n for n, p in _HEADINGS.items() if re.fullmatch(p, text, re.IGNORECASE)), None)
        if name:
            found.append((start, end, name))
    names = {name for *_, name in found}
    has_money = "amount" in names or {"Out", "In"} <= names
    return found if "date" in names and "kind" in names and has_money else []


def _nearest(columns: list[tuple[int, int, str]], start: int, end: int) -> str:
    def far(column: tuple[int, int, str]) -> float:
        left, right, _ = column
        if start < right and left < end:
            return 0
        return min(abs(left - start), abs(right - end), abs((left + right - start - end) / 2))

    return min(columns, key=far)[2]


def _table_rows(pages: list[str]) -> tuple[list[_Row], bool]:
    """Rows of a table read by its headings, and whether it prints a balance."""
    rows: list[_Row] = []
    sides: list[str] = []
    columns: list[tuple[int, int, str]] = []
    for page in pages:
        for line in page.splitlines():
            if heading := _headings(line):
                columns = heading
                continue
            if not columns or not line.strip() or _FOOTER_RE.search(line):
                continue
            placed = [(_nearest(columns, a, b), text) for a, b, text in _cells(line)]
            texts: dict[str, str] = {}
            for name, text in placed:
                texts[name] = f"{texts[name]} {text}" if name in texts else text
            when = texts.get("date", "")
            if find_date(when):
                clock = re.search(r"\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?", when, re.IGNORECASE)
                day = when[: clock.start()] if clock else when
                rows.append(_Row(day.strip(" ,"), ""))
                sides.append("")
                rows[-1].time = clock[0] if clock else ""
            elif not rows:
                continue
            elif not any(name in texts for name in ("date", "kind", "party", "id", "time")):
                continue  # totals under the table
            row = rows[-1]
            late = re.search(
                r"\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?", texts.get("time", when), re.IGNORECASE
            )
            row.time = row.time or (late[0] if late else "")
            row.text = f"{row.text} {texts.get('kind', '')}".strip()
            row.details = f"{row.details} {texts.get('party', '')}".strip()
            row.trx = row.trx or re.sub(r"\s", "", texts.get("id", ""))
            sides[-1] = sides[-1] or texts.get("side", "")
            if texts.get("amount", "").startswith("+"):
                sides[-1] = "cr"
            for name in _MONEY:
                value = texts.get(name, "")
                if name not in row.amounts and _NUMBER_RE.fullmatch(value):
                    row.amounts[name] = float(
                        re.sub(r"[^\d.-]", "", re.sub(r"(?i)tk\.?|bdt\.?", "", value))
                    )
    has_balance = any(name == "Balance" for *_, name in columns)
    for i, row in enumerate(rows):
        _split_amount(row, sides[i])
    if has_balance:
        _direct_by_balance(rows)
    return rows, has_balance


def _split_amount(row: _Row, side: str) -> None:
    """One "Amount" column says which way the money went by its sign or by a Dr/Cr column."""
    for name in ("Out", "In"):
        row.amounts[name] = abs(row.amounts.get(name, 0.0))
    if "amount" not in row.amounts:
        return
    amount = row.amounts["amount"]
    if re.match(r"\s*(?:dr|debit)", side, re.IGNORECASE) or amount < 0:
        row.amounts["Out"] = abs(amount)
    elif re.match(r"\s*(?:cr|credit)", side, re.IGNORECASE):
        row.amounts["In"] = amount


def _direct_by_balance(rows: list[_Row]) -> None:
    """An amount with no sign and no Dr/Cr went the way the balance moved."""
    unknown = [
        r for r in rows if r.amounts.get("amount") and not (r.amounts["Out"] or r.amounts["In"])
    ]
    if not unknown:
        return
    newest_first = (_when(rows[0]) or _LAST) > (_when(rows[-1]) or _LAST)
    ordered = rows[::-1] if newest_first else rows
    for before, row in zip([None, *ordered], ordered, strict=False):
        if row not in unknown:
            continue
        old = before.amounts.get("Balance") if before else None
        if old is None:  # nothing before the first row, so its type has to tell
            rose = bool(_INCOMING_RE.search(row.text))
        else:
            rose = row.amounts.get("Balance", 0.0) > old
        row.amounts["In" if rose else "Out"] = row.amounts["amount"]


def parse_statement(data: bytes, password: str = "") -> list[Transaction]:
    """Transactions in the statement, oldest first."""
    if not data.startswith(b"%PDF"):
        raise StatementError("The statement must be the PDF from the wallet app")
    pages = _pages(data, password)
    rows, checked = _rows(pages), True
    if not rows:
        rows, checked = _table_rows(pages)
    if not rows:
        raise StatementError("No transactions were found in this PDF")
    if checked:
        wrong, unproven = _check(rows, pages)
        if len(wrong) > max(2, len(rows) // 20):
            raise StatementError("The balances in this statement do not add up")
        # An edited amount no longer fits its balance, so it is not counted
        kept = [(row, i == unproven) for i, row in enumerate(rows) if i not in wrong]
    else:
        kept = [(row, True) for row in rows]
    found = [t for row, doubtful in kept if (t := _transaction(row, doubtful))]
    if not found:
        raise StatementError("No transactions were found in this PDF")
    unique = {t.raw_hash: t for t in found}
    return sorted(unique.values(), key=lambda t: t.date)

"""Bangladeshi MFS and banking SMS parser.

Implements two-stage parsing:
1. High-throughput deterministic regex parser for bKash, Nagad, Rocket, Upay, bank, and utility bills.
2. PII-redacted LLM fallback (DeepSeek) for unseen, complex, or conversational formats.

Follows PLAN_CONTEXT.md §6: Raw SMS text is NEVER stored in database or persistent logs.
"""

import csv
import hashlib
import io
import logging
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Literal, NamedTuple
from xml.sax.saxutils import unescape

from pydantic import BaseModel, Field

from app.core.fx import to_bdt
from app.llm.client import AIUnavailableError, get_llm_client
from app.privacy.redaction import redact_pii

logger = logging.getLogger("trustledger.sms")

# Conversion table for Bengali digits ০-৯ to standard Arabic numerals 0-9
BANGLA_DIGITS_TABLE = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

PROMPT_FILE_PATH = Path(__file__).resolve().parent / "prompts" / "sms_parser.md"

TransactionType = Literal[
    "income", "bill", "recharge", "remittance", "savings", "transfer", "other"
]
TransactionDirection = Literal["in", "out"]


class Transaction(BaseModel):
    """Structured financial transaction extracted from SMS."""

    date: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Transaction execution date and time",
    )
    amount_bdt: float = Field(..., ge=0.0, description="Transaction amount in BDT")
    direction: TransactionDirection = Field(
        ..., description="'in' for credits/receipts, 'out' for debits/payments"
    )
    type: TransactionType = Field(
        ...,
        description="Transaction category: income | bill | recharge | remittance | savings | transfer | other",
    )
    counterparty: str | None = Field(
        default=None, description="Sender, merchant, biller, or receiver name/institution"
    )
    txn_id: str | None = Field(default=None, description="Unique MFS/Bank transaction identifier")
    raw_hash: str = Field(
        ..., description="SHA-256 fingerprint of the raw message for deduplication"
    )
    confidence: float = Field(
        default=0.95, ge=0.0, le=1.0, description="Extraction confidence score (0.0 - 1.0)"
    )


@lru_cache(maxsize=1)
def load_sms_parser_prompt() -> str:
    """Load XML-structured SMS parser system prompt."""
    if PROMPT_FILE_PATH.exists():
        return PROMPT_FILE_PATH.read_text(encoding="utf-8")
    return (
        "<system_prompt>\n"
        "<role>You are an expert financial transaction extraction system for Bangladeshi SMS.</role>\n"
        "</system_prompt>"
    )


def normalize_bangla_digits(text: str) -> str:
    """Translate Bengali digits to standard ASCII digits."""
    return text.translate(BANGLA_DIGITS_TABLE)


def compute_raw_hash(text: str) -> str:
    """Compute deterministic SHA-256 fingerprint of raw text without persisting content."""
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def extract_amount(text: str) -> float | None:
    """Extract numeric amount from text handling commas and decimal points."""
    m = re.search(
        r"(?:Tk|BDT|৳|টাকা|পরিমাণ)\s*[:.]?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", text, re.IGNORECASE
    )
    if not m:
        m = re.search(r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*(?:Tk|BDT|টাকা)", text, re.IGNORECASE)
    if m:
        raw_num = m.group(1).replace(",", "")
        try:
            return float(raw_num)
        except ValueError:
            return None
    return None


def extract_trx_id(text: str) -> str | None:
    """Extract MFS or banking TrxID."""
    m = re.search(
        r"(?:TrxID|TxnID|Trx\s*Id|ট্রানজেকশন\s*আইডি)\s*[:.\s]*([A-Za-z0-9]+)", text, re.IGNORECASE
    )
    return m.group(1) if m else None


MONTHS = {
    name: i
    for i, names in enumerate(
        (
            "jan january জানুয়ারি জানুয়ারি",
            "feb february ফেব্রুয়ারি ফেব্রুয়ারি",
            "mar march মার্চ",
            "apr april এপ্রিল",
            "may মে",
            "jun june জুন",
            "jul july জুলাই",
            "aug august আগস্ট",
            "sep sept september সেপ্টেম্বর",
            "oct october অক্টোবর",
            "nov november নভেম্বর",
            "dec december ডিসেম্বর",
        ),
        start=1,
    )
    for name in names.split()
}
_TIME = r"(?:[\s,T]+(?:at\s+)?(\d{1,2}):(\d{2})(?::\d{2})?(?:\s*([AaPp])\.?[Mm]\b)?)?"
_ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})" + _TIME)
_NUMERIC_DATE = re.compile(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})(?!\d)" + _TIME)
_NAMED_DATE = re.compile(
    r"(?<!\d)(\d{1,2})[\s-]*("
    + "|".join(sorted(MONTHS, key=len, reverse=True))
    + r")[\s,.-]*(\d{4}|\d{2})(?!\d)"
    + _TIME,
    re.IGNORECASE,
)


def find_date(text: str) -> datetime | None:
    """Date printed in a message (day first, as in Bangladesh), or None."""
    for pattern in (_ISO_DATE, _NAMED_DATE, _NUMERIC_DATE):
        for m in pattern.finditer(text):
            first, middle, last, hour_s, minute_s, half = m.groups()
            day, year = (last, first) if pattern is _ISO_DATE else (first, last)
            month = MONTHS.get(middle.lower()) or int(middle)
            hour = 12 if hour_s is None else int(hour_s)
            if half:
                hour = hour % 12 + (12 if half.lower() == "p" else 0)
            try:
                return datetime(
                    int(year) + (2000 if len(year) == 2 else 0),
                    month,
                    int(day),
                    hour,
                    int(minute_s or 0),
                    tzinfo=UTC,
                )
            except ValueError:
                continue
    return None


def extract_date(text: str) -> datetime:
    """Printed date, or now when the message has none."""
    return find_date(text) or datetime.now(UTC)


_NOTICE_RE = re.compile(
    r"\bis due\b|\bdue (?:on|date|by)\b|\blast date\b|\bplease pay\b|\bpay (?:before|by|within)\b"
    r"|\boffers?\b|\bcash ?back\b|\bbonus\b|\bdiscount\b|\bvalid (?:till|until)\b|\bt&c\b|\botp\b"
    r"|বকেয়া|বকেয়া|শেষ তারিখ|অফার|ক্যাশব্যাক|বোনাস|ওটিপি",
    re.IGNORECASE,
)
CASH_OUT = "Cash out"
CUSTOMER_PAYMENT = "Customer payment"  # a customer paid this shop
SHOP_PAYMENT = "Payment"

_DONE_RE = re.compile(
    r"\bsuccessful(?:ly)?\b|\breceived\b|\b(?:credited|debited|withdrawn)\b|\b(?:trx|txn)\s*id\b"
    r"|সফল|হয়েছে|হয়েছে|পেয়েছেন|পেয়েছেন",
    re.IGNORECASE,
)
_NOT_DONE_RE = re.compile(
    r"\bnot (?:yet )?(?:been )?(?:received|paid)\b|\bunpaid\b|\boverdue\b|অপরিশোধিত", re.IGNORECASE
)


_MPESA_RE = re.compile(r"^\s*[A-Z0-9]{10}\s+confirmed\b", re.IGNORECASE)
# a balance check: no money moved
_MPESA_BALANCE_RE = re.compile(
    r"confirmed\s*\.?\s*your\b[^.]*\bbalance (?:is|was)\b", re.IGNORECASE
)
_KSH_RE = re.compile(r"\b(?:Ksh|KES)\.?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", re.IGNORECASE)
# first match wins; names in the message are never kept
_MPESA_KINDS: tuple[tuple[str, TransactionDirection, TransactionType, str], ...] = (
    (r"revers|fuliza m-?pesa amount", "out", "other", "M-Pesa"),
    (r"received\b.*\bfrom\b.*\b(?:western union|moneygram|remit)", "in", "remittance", "Foreign Remittance"),
    (r"you have received", "in", "income", "Money Received"),
    (r"\bgive\b.*\bcash to\b", "in", "transfer", "Cash deposit"),
    (r"airtime", "out", "recharge", "Mobile Airtime"),
    (r"transferred\b.*(?:m-?shwari|kcb m-?pesa|\block savings\b|ziidi)", "out", "savings", "Savings"),
    (r"withdraw", "out", "transfer", CASH_OUT),
    (r"kplc|\bwater\b|\bdstv\b|gotv|zuku|nhif|\bsha\b", "out", "bill", "Utility Bill"),
    (r"\bpaid to\b", "out", "transfer", SHOP_PAYMENT),
    (r"\bsent to\b.*\bfor account\b", "out", "transfer", SHOP_PAYMENT),
    (r"\bsent to\b", "out", "transfer", "Send Money"),
)  # fmt: skip


def parse_mpesa(text: str, raw_hash: str) -> Transaction | None:
    """Safaricom M-Pesa confirmation, converted from shillings to taka."""
    amount = _KSH_RE.search(text)
    if not _MPESA_RE.search(text) or not amount:
        return None
    # the balance and marketing lines that follow name other services
    body = re.split(r"new m-?pesa balance|new business balance", text, flags=re.IGNORECASE)[0]
    for pattern, direction, kind, party in _MPESA_KINDS:
        if re.search(pattern, body, re.IGNORECASE | re.DOTALL):
            if party == "Savings" and re.search(
                r"\bfrom\b.*(?:shwari|kcb|ziidi)", body, re.IGNORECASE
            ):
                direction, kind = "in", "transfer"  # taking savings out is not income
            return Transaction(
                date=extract_date(text),
                amount_bdt=to_bdt(float(amount.group(1).replace(",", "")), "KES"),
                direction=direction,
                type=kind,
                counterparty=party,
                txn_id=text.split()[0].upper(),
                raw_hash=raw_hash,
            )
    return None


def is_notice(text: str) -> bool:
    """Adverts, bill reminders and OTPs mention money but moved none.

    Counting a reminder as a paid bill would improve a borrower's payment record for nothing.
    """
    if _MPESA_RE.search(text):  # confirmations often end with an advert
        return bool(_MPESA_BALANCE_RE.search(text))
    if _NOT_DONE_RE.search(text):
        return True
    return bool(_NOTICE_RE.search(text)) and not _DONE_RE.search(text)


def parse_regex_stage(text: str, raw_hash: str) -> Transaction | None:
    """Stage 1: High-speed regex parsing for known Bangladeshi MFS and banking SMS formats."""
    norm_text = normalize_bangla_digits(text)
    mpesa = parse_mpesa(norm_text, raw_hash)
    if mpesa:
        return mpesa
    lower = norm_text.lower()

    # Check for failed transactions -> classify as other/failed
    if any(k in lower for k in ("failed", "unsuccessful", "declined", "canceled", "বাতিল", "ব্যর্থ")):
        amount = extract_amount(norm_text) or 0.0
        return Transaction(
            date=extract_date(norm_text),
            amount_bdt=amount,
            direction="out",
            type="other",
            counterparty="Failed Transaction",
            txn_id=extract_trx_id(norm_text),
            raw_hash=raw_hash,
        )

    parsed_amount = extract_amount(norm_text)
    if parsed_amount is None:
        return None
    amount = parsed_amount

    txn_id = extract_trx_id(norm_text)
    txn_date = extract_date(norm_text)

    # 1. Remittance
    if any(
        k in lower for k in ("remittance", "western union", "moneygram", "রেমিট্যান্স", "প্রবাসী আয়")
    ):
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="in",
            type="remittance",
            counterparty="Foreign Remittance",
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    # 2. Mobile Recharge (must precede fee checks to prevent "recharge" matching "charge")
    if any(k in lower for k in ("recharge", "airtime", "রিচার্জ", "টপ আপ")):
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="out",
            type="recharge",
            counterparty="Mobile Airtime",
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    # 3. Utility Bills
    bill_keywords = (
        "desco",
        "dpdc",
        "wasa",
        "titas",
        "nesco",
        "breb",
        "btcl",
        "carnival",
        "electricity",
        "পল্লী বিদ্যুৎ",
        "বিল পরিশোধ",
        "গ্যাস বিল",
        "বিদ্যুৎ বিল",
        "পানির বিল",
    )
    if re.search(r"\bbill(?:s|er|ing|pay)?\b", lower) or any(k in lower for k in bill_keywords):
        counterparty = "Utility Biller"
        for kw in ("desco", "dpdc", "wasa", "titas", "nesco", "breb", "btcl", "carnival"):
            if kw in lower:
                counterparty = kw.upper()
                break
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="out",
            type="bill",
            counterparty=counterparty,
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    # 4. Salary / Income
    salary_keywords = ("salary", "payroll", "বেতন", "মজুরি", "উপবৃত্তি")
    if any(k in lower for k in salary_keywords):
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="in",
            type="income",
            counterparty="Employer / Payroll",
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    # 5. DPS / Savings
    if any(k in lower for k in ("dps", "savings", "সঞ্চয়", "ডিপিএস")):
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="out",
            type="savings",
            counterparty="Savings / DPS",
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    # 6. Service fee / adjustments / other debits
    if any(k in lower for k in ("fee deduction", "service fee", "annual sms", "চার্জ", "ফি কর্তন")):
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="out",
            type="other",
            counterparty="Service Fee / Bank",
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    # Merchant accounts: "received payment" would otherwise match the outgoing "payment" rule
    if re.search(
        r"\breceived (?:a )?(?:merchant )?payment\b|\bpayment received\b|পেমেন্ট (?:পেয়েছেন|পেয়েছেন)",
        lower,
    ):
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="in",
            type="income",
            counterparty=CUSTOMER_PAYMENT,
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    # 7. Cash In / Money Received (Inflow)
    if any(
        k in lower
        for k in (
            "received tk",
            "received from",
            "money received",
            "add money",
            "cash in",
            "deposit",
            "টাকা জমা",
            "টাকা পেয়েছেন",
            "পেয়েছেন",
            "পেয়েছেন",
            "জমা হয়েছে",
            "ক্রেডিট",
            "credited",
            "ক্যাশ ইন",
        )
    ):
        counterparty = "Agent / Sender"
        from_m = re.search(
            r"from\s+([A-Za-z0-9_\s]+?)(?:\.|\s+ref|\s+fee|\s+balance|\s+trxid)",
            norm_text,
            re.IGNORECASE,
        )
        if "add money" in lower:
            counterparty = "Add Money"
        elif from_m:
            counterparty = from_m.group(1).strip()
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="in",
            type="income" if "salary" in lower else "transfer",
            counterparty=counterparty,
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    # 8. Send Money / Payment / Cash Out (Outflow)
    if any(
        k in lower
        for k in (
            "send money",
            "payment tk",
            "payment of tk",
            "payment to",
            "merchant payment",
            "cash out",
            "debited",
            "withdrawn",
            "টাকা পাঠানো",
            "পেমেন্ট",
            "ক্যাশ আউট",
        )
    ):
        # Shopping and cash-outs share the "transfer" type; the name keeps them apart from
        # money sent to family (see features.is_family_transfer)
        to_person = any(k in lower for k in ("send money", "sent to", "transfer", "টাকা পাঠানো"))
        if to_person:
            counterparty = "Receiver"
        elif any(k in lower for k in ("cash out", "withdrawn", "ক্যাশ আউট")):
            counterparty = CASH_OUT
        else:
            counterparty = SHOP_PAYMENT
        to_m = re.search(
            r"to\s+([A-Za-z0-9_\s]+?)(?:\.|\s+fee|\s+balance|\s+trxid)", norm_text, re.IGNORECASE
        )
        shop = re.search(
            r"payment to\s+['\"‘“]?(.+?)['\"’”]?\s+is successful|^\s*merchant:\s*(.+?)\s*$",
            normalize_bangla_digits(text),
            re.IGNORECASE | re.MULTILINE,
        )
        if shop and counterparty == SHOP_PAYMENT:
            counterparty = f"{SHOP_PAYMENT}: {(shop[1] or shop[2]).strip()}"
        elif to_m and counterparty != CASH_OUT:
            name = to_m.group(1).strip()
            counterparty = name if to_person else f"{SHOP_PAYMENT}: {name}"
        purchase = "debited" in lower and not to_person
        return Transaction(
            date=txn_date,
            amount_bdt=amount,
            direction="out",
            type="other" if purchase else "transfer",
            counterparty=counterparty,
            txn_id=txn_id,
            raw_hash=raw_hash,
        )

    return None


# Each fallback costs seconds on a local model; the rest of a huge export stays low-confidence
MAX_LLM_MESSAGES = 30
MONEY_RE = re.compile(
    r"\b(?:tk|bdt|taka|credited|debited|paid|payment|deposit|withdraw\w*)\b|tk\.?\s*\d|টাকা|৳",
    re.IGNORECASE,
)


class SmsExtraction(BaseModel):
    """What the language model reads from one message."""

    is_transaction: bool = Field(
        default=True, description="False for offers, OTPs, reminders and personal messages"
    )
    amount_bdt: float = Field(..., ge=0.0, description="Transaction amount, not the balance or fee")
    direction: TransactionDirection = Field(..., description="'in' received, 'out' paid or sent")
    type: TransactionType
    counterparty: str | None = None
    txn_id: str | None = None


def looks_financial(text: str) -> bool:
    """Only messages with a number and a money word may reach the language model."""
    return bool(re.search(r"\d", text) and MONEY_RE.search(text))


def _low_confidence(text: str, raw_hash: str) -> Transaction:
    norm = normalize_bangla_digits(text)
    return Transaction(
        date=extract_date(norm),
        amount_bdt=extract_amount(norm) or 0.0,
        direction="out",
        type="other",
        counterparty=None,
        txn_id=extract_trx_id(norm),
        raw_hash=raw_hash,
        confidence=0.35,
    )


def _ask_llm(text: str, raw_hash: str) -> Transaction | None:
    """Model extraction checked against the message. None means it is not a transaction."""
    norm = normalize_bangla_digits(text)
    result = SmsExtraction.model_validate(
        get_llm_client().chat(
            messages=[
                {"role": "system", "content": load_sms_parser_prompt()},
                {"role": "user", "content": f"Parse this SMS:\n{redact_pii(norm)}"},
            ],
            schema=SmsExtraction,
        )
    )
    if not result.is_transaction:
        return None
    printed = {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", norm)}
    if result.amount_bdt not in printed:
        return _low_confidence(text, raw_hash)  # the model invented an amount
    # Dates and IDs are copied from the message by rule, never from the model
    return Transaction(
        date=extract_date(norm),
        amount_bdt=result.amount_bdt,
        direction=result.direction,
        type=result.type,
        counterparty=result.counterparty,
        txn_id=extract_trx_id(norm),
        raw_hash=raw_hash,
        confidence=0.85,
    )


def parse_llm_stage(text: str, raw_hash: str) -> Transaction:
    """Stage 2: Fallback to LLM parser after scrubbing PII with Presidio."""
    try:
        return _ask_llm(text, raw_hash) or _low_confidence(text, raw_hash)
    except Exception as e:  # noqa: BLE001
        logger.warning(
            "LLM SMS extraction failed (%s); using low-confidence rules", type(e).__name__
        )
    return _low_confidence(text, raw_hash)


class ExportedSms(NamedTuple):
    body: str
    received_at: datetime | None = None  # from the export file, when it has one


def _export_time(value: str | None) -> datetime | None:
    """Epoch milliseconds (Android backups) or a printed date (CSV exports)."""
    value = (value or "").strip()
    if re.fullmatch(r"\d{12,13}", value):
        return datetime.fromtimestamp(int(value) / 1000, tz=UTC)
    return find_date(normalize_bangla_digits(value))


def _xml_records(text: str) -> list[ExportedSms]:
    try:
        rows = [
            (el.attrib.get("body") or el.attrib.get("msg") or el.text, el.attrib.get("date"))
            for el in ET.fromstring(text).iter("sms")
        ]
    except ET.ParseError:  # truncated or hand-edited backup
        rows = [(unescape(m), None) for m in re.findall(r'body="([^"]+)"', text)]
    return [ExportedSms(b.strip(), _export_time(d)) for b, d in rows if b and b.strip()]


def _csv_records(text: str, is_csv_file: bool) -> list[ExportedSms]:
    try:
        rows = [r for r in csv.reader(io.StringIO(text)) if r]
    except csv.Error:
        return []
    if len(rows) < 2:
        return []
    header = [h.strip().lower() for h in rows[0]]
    body_col = next(
        (header.index(c) for c in ("body", "message", "sms", "text", "content") if c in header),
        None,
    )
    if body_col is None:
        longest = [max(r, key=len).strip() for r in rows] if is_csv_file else []
        return [ExportedSms(b) for b in longest if len(b) > 15]
    date_col = next(
        (
            i
            for i, h in enumerate(header)
            if h in ("date", "time", "datetime", "timestamp", "received")
        ),
        None,
    )
    return [
        ExportedSms(
            r[body_col].strip(),
            _export_time(r[date_col]) if date_col is not None and len(r) > date_col else None,
        )
        for r in rows[1:]
        if len(r) > body_col and r[body_col].strip()
    ]


_RECEIPT_END_RE = re.compile(
    r"^(\s*\d{1,2}/\d{1,2}/\d{4}\s+\d{1,2}:\d{2}(?::\d{2})?)\s*$", re.MULTILINE
)
_FIELD_LINE_RE = re.compile(
    r"^(?:amount|sender|receiver|biller|scheme|number|customer|ref|fee|comm|charge|balance|mobile"
    r"|uddokta|merchant|from|to|incentive|t(?:rx|xn)\s*id"
    r"|পরিমাণ|প্রেরক|প্রাপক|উদ্যোক্তা|রেফারেন্স|ফি|চার্জ|ব্যালেন্স)\s*:",
    re.IGNORECASE,
)


def _text_records(text: str) -> list[ExportedSms]:
    """One message per line, except receipts printed as a block of "Field: value" lines."""
    records: list[ExportedSms] = []
    # Nagad ends each receipt with a line that is only a date and time; people paste many in a row
    text = _RECEIPT_END_RE.sub(r"\1\n\n", text)
    for block in re.split(r"\n\s*\n", text):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        fields = sum(bool(_FIELD_LINE_RE.match(line)) for line in lines)
        one_amount = sum(line.lower().startswith("amount") for line in lines) == 1
        one_id = (
            sum(bool(re.match(r"(?:trx|txn)\s*id\b", line, re.IGNORECASE)) for line in lines) == 1
        )
        if fields >= 2 and (one_amount or one_id):
            records.append(ExportedSms("\n".join(lines)))
        else:
            records.extend(ExportedSms(line) for line in lines)
    return records


def extract_records(content: str | bytes, filename: str | None = None) -> list[ExportedSms]:
    """Messages and their timestamps from .txt, .csv, Android backup .xml, or pasted text."""
    text = content.decode("utf-8", errors="replace") if isinstance(content, bytes) else content
    text = text.replace("\r\n", "\n").strip().lstrip("\ufeff")
    name = (filename or "").lower()
    if not text:
        return []
    if name.endswith(".xml") or text.startswith("<?xml") or "<smses" in text:
        records = _xml_records(text)
        if records:
            return records
    first_line = text.split("\n", 1)[0].lower()
    has_header = "," in first_line and any(
        c in first_line for c in ("body", "message", "sms", "text", "content")
    )
    if name.endswith(".csv") or has_header:
        records = _csv_records(text, name.endswith(".csv"))
        if records:
            return records
    return _text_records(text)


def extract_messages_from_export(content: str | bytes, filename: str | None = None) -> list[str]:
    """Message texts only."""
    return [r.body for r in extract_records(content, filename)]


def parse_upload(
    content: str | bytes, filename: str | None = None, use_llm_fallback: bool = True
) -> list[Transaction]:
    """Transactions in an uploaded export."""
    records = extract_records(content, filename)
    return parse_sms_batch(
        [r.body for r in records], use_llm_fallback, [r.received_at for r in records]
    )


def parse_sms(raw_text: str, use_llm_fallback: bool = True) -> Transaction:
    """Parse single SMS string into a structured Transaction.

    Stage 1 regex runs first. If unrecognized and fallback is enabled, invokes Stage 2 LLM.
    """
    raw_hash = compute_raw_hash(raw_text)

    parsed = parse_regex_stage(raw_text, raw_hash)
    if parsed is not None:
        return parsed

    if use_llm_fallback:
        return parse_llm_stage(raw_text, raw_hash)

    return Transaction(
        date=extract_date(raw_text),
        amount_bdt=extract_amount(raw_text) or 0.0,
        direction="out",
        type="other",
        counterparty=None,
        txn_id=extract_trx_id(raw_text),
        raw_hash=raw_hash,
    )


def parse_sms_batch(
    sms_list: list[str],
    use_llm_fallback: bool = True,
    received_at: list[datetime | None] | None = None,
) -> list[Transaction]:
    """Parse SMS messages with deduplication by TrxID and raw_hash.

    received_at holds the export's own timestamps, used when a message prints no date.
    """
    transactions: list[Transaction] = []
    seen_ids: set[str] = set()
    llm_calls = 0

    for i, raw_sms in enumerate(sms_list):
        if not raw_sms or not raw_sms.strip() or is_notice(raw_sms):
            continue
        received = received_at[i] if received_at else None
        printed_date = find_date(normalize_bangla_digits(raw_sms))
        # identical undated alerts on different days are different payments
        when = "" if printed_date or not received else received.isoformat()
        raw_hash = compute_raw_hash(raw_sms + when)
        if raw_hash in seen_ids:
            continue
        trx = parse_regex_stage(raw_sms, raw_hash)
        if trx is None:
            if not looks_financial(raw_sms):
                continue  # personal messages, OTPs and offers are ignored
            if use_llm_fallback and llm_calls < MAX_LLM_MESSAGES:
                llm_calls += 1
                try:
                    trx = _ask_llm(raw_sms, raw_hash)
                    if trx is None:
                        continue
                except AIUnavailableError:
                    logger.warning("AI provider is down; remaining SMS use rules only")
                    use_llm_fallback = False
                    trx = _low_confidence(raw_sms, raw_hash)
                except Exception as e:  # noqa: BLE001 - one bad reply must not lose the export
                    logger.warning("LLM SMS extraction failed (%s)", type(e).__name__)
                    trx = _low_confidence(raw_sms, raw_hash)
            else:
                trx = _low_confidence(raw_sms, raw_hash)
            if trx.amount_bdt <= 0:
                continue
        seen_ids.add(raw_hash)
        if trx.txn_id:
            if trx.txn_id in seen_ids:
                continue
            seen_ids.add(trx.txn_id)
        if printed_date is None:
            if received:
                trx.date = received
            else:  # dated today for want of better: the borrower must check it
                trx.confidence = min(trx.confidence, 0.6)
        transactions.append(trx)

    transactions.sort(key=lambda t: t.date)
    return transactions

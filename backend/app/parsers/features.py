"""Feature extraction and engineering from parsed SMS transactions and documents.

Computes the 10 alternative credit scoring features, enforces the <3 month history
bhorsha handoff policy, and clips derived metrics against empirical training distributions.
"""

import json
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import BaseModel, Field

from app.core.features import FEATURE_NAMES
from app.parsers.business import apply_declared_income, business_health
from app.parsers.sms import CASH_OUT, SHOP_PAYMENT, Transaction, find_date, normalize_bangla_digits

# Default path to precomputed empirical feature ranges
DEFAULT_RANGES_PATH = Path(__file__).resolve().parents[3] / "models" / "feature_ranges.json"


# Bills are assumed due on this day of the month when no bill photo says otherwise
DEFAULT_DUE_DAY = 25


class FeatureExtractionResult(BaseModel):
    """Result of feature extraction from transactions."""

    features: dict[str, float | None]
    needs_bhorsha: bool = Field(
        ...,
        description="True if applicant has < 3 months wallet history, requiring Bhorsha assessment",
    )
    months_on_wallet: float = Field(
        ..., description="Calculated span on mobile wallet in calendar months"
    )
    total_transactions: int = Field(..., description="Count of parsed transactions analyzed")
    insights: dict[str, Any] = Field(
        default_factory=dict, description="Wallet inflow, shop metrics and farm forecast"
    )


def is_family_transfer(t: Transaction) -> bool:
    """Money sent to a person; cash-outs and shop payments are "transfer" too but do not count."""
    return (
        t.type == "transfer"
        and t.direction == "out"
        and not (t.counterparty or "").startswith((CASH_OUT, SHOP_PAYMENT))
    )


def load_feature_ranges(
    path: Path | str | None = None,
) -> dict[str, dict[str, float]]:
    """Load empirical training distribution bounds for feature clipping."""
    ranges_file = Path(path) if path else DEFAULT_RANGES_PATH
    if not ranges_file.exists():
        return {}
    try:
        with open(ranges_file, encoding="utf-8") as f:
            data: dict[str, dict[str, float]] = json.load(f)
            return data
    except Exception:  # noqa: BLE001
        return {}


def clip_feature_value(
    feature_name: str,
    val: float | None,
    ranges: dict[str, dict[str, float]] | None = None,
) -> float | None:
    """Clip a numeric feature value to the empirical min/max bounds observed in training data."""
    if val is None or np.isnan(val):
        return None

    if ranges and feature_name in ranges:
        min_val = ranges[feature_name].get("min", float("-inf"))
        max_val = ranges[feature_name].get("max", float("inf"))
        val = max(min_val, min(max_val, float(val)))

    return round(float(val), 4)


def bill_due_date(bill: dict[str, Any]) -> datetime | None:
    due = find_date(normalize_bangla_digits(str(bill.get("due_date") or "")))
    return due.replace(hour=0, minute=0) if due else None


def ocr_due_day(ocr_bills: list[dict[str, Any]] | None) -> int | None:
    """Day of month of the most common due date across OCR'd utility bills."""
    days = [due.day for bill in ocr_bills or [] if (due := bill_due_date(bill))]
    return max(set(days), key=days.count) if days else None


def paid_on_time(bill: dict[str, Any]) -> bool | None:
    """True if stamped paid, False if unpaid after its due date, None if it proves nothing yet."""
    if bill.get("paid"):
        return True
    due = bill_due_date(bill)
    if bill.get("paid") is False and due and datetime.now(UTC) > due + timedelta(days=1):
        return False
    return None


def photo_bills_on_time(ocr_bills: list[dict[str, Any]] | None) -> float | None:
    """Share of bill photos that prove an on-time payment, ignoring those that prove nothing."""
    flagged = [
        paid
        for b in ocr_bills or []
        if b.get("document_type", "utility_bill") == "utility_bill"
        and (paid := paid_on_time(b)) is not None
    ]
    return sum(flagged) / len(flagged) if flagged else None


def extract_features(
    transactions: list[Transaction],
    requested_amount_bdt: float | None = None,
    ocr_bills: list[dict[str, Any]] | None = None,
    default_due_day: int = DEFAULT_DUE_DAY,
    ranges_path: Path | str | None = None,
    farm: dict[str, Any] | None = None,
) -> FeatureExtractionResult:
    """The 10 model features, with bill photos, khata pages and farm income merged in.

    Bill and khata photos count even without a usable wallet history. They never replace the
    Bhorsha interview, which is still required below 3 months of wallet history.
    """
    ranges = load_feature_ranges(ranges_path)
    result = _wallet_features(
        transactions, requested_amount_bdt, ocr_bills, default_due_day, ranges
    )
    features = result.features
    if features["bills_on_time"] is None:
        features["bills_on_time"] = clip_feature_value(
            "bills_on_time", photo_bills_on_time(ocr_bills), ranges
        )
    business = business_health(transactions, ocr_bills)
    result.insights = {
        "wallet_inflow_bdt": features["monthly_inflow_bdt"],
        "business": business.model_dump() if business else None,
        "farm": farm,
    }
    merged = apply_declared_income(features, result.insights, requested_amount_bdt)
    result.features = {f: clip_feature_value(f, merged[f], ranges) for f in FEATURE_NAMES}
    return result


def _wallet_features(
    transactions: list[Transaction],
    requested_amount_bdt: float | None,
    ocr_bills: list[dict[str, Any]] | None,
    default_due_day: int,
    ranges: dict[str, dict[str, float]],
) -> FeatureExtractionResult:
    """Extract and validate the 10 model features from structured transactions.

    Rules:
    - Users with < 3 months of history have wallet features set to None and needs_bhorsha=True.
    - All features are clipped to training distributions in models/feature_ranges.json.
    """
    total_txns = len(transactions)

    if total_txns == 0:
        empty_features: dict[str, float | None] = {f: None for f in FEATURE_NAMES}
        return FeatureExtractionResult(
            features=empty_features,
            needs_bhorsha=True,
            months_on_wallet=0.0,
            total_transactions=0,
        )

    # Sort transactions chronologically
    sorted_txs = sorted(transactions, key=lambda t: t.date)
    first_date = sorted_txs[0].date
    last_date = sorted_txs[-1].date

    # Calculate wallet tenure in fractional months
    delta_days = max(0.0, (last_date - first_date).total_seconds() / 86400.0)
    tenure_months = round(delta_days / 30.4375, 2)

    # Short history rule (< 3 months) -> delegate to Bhorsha psychometric chat
    if tenure_months < 3.0:
        empty_features = {f: None for f in FEATURE_NAMES}
        return FeatureExtractionResult(
            features=empty_features,
            needs_bhorsha=True,
            months_on_wallet=tenure_months,
            total_transactions=total_txns,
        )

    # Build calendar months list spanning history
    cur = first_date.replace(day=1)
    all_months: list[str] = []
    while cur <= last_date:
        all_months.append(cur.strftime("%Y-%m"))
        year = cur.year + (cur.month // 12)
        month = (cur.month % 12) + 1
        cur = cur.replace(year=year, month=month, day=1)

    effective_months = max(tenure_months, float(len(all_months)), 1.0)

    # 1. Monthly inflow & income volatility
    monthly_inflows: dict[str, float] = defaultdict(float)
    for t in sorted_txs:
        if t.direction == "in" or t.type in ("income", "salary"):
            m_key = t.date.strftime("%Y-%m")
            monthly_inflows[m_key] += t.amount_bdt

    inflow_series = [monthly_inflows.get(m, 0.0) for m in all_months]
    monthly_inflow_bdt = float(np.median(inflow_series)) if inflow_series else 0.0
    mean_inflow = float(np.mean(inflow_series)) if inflow_series else 0.0
    std_inflow = float(np.std(inflow_series)) if inflow_series else 0.0
    income_volatility = (std_inflow / mean_inflow) if mean_inflow > 0 else 0.0

    # 2. Transaction frequency per month
    txn_per_month = total_txns / effective_months

    # 3. Bills on time = bills paid by due date / bills seen.
    # Due day comes from an OCR'd bill when available, else default_due_day.
    due_day = ocr_due_day(ocr_bills) or default_due_day
    bill_txs = [t for t in sorted_txs if t.type == "bill"]
    on_time = sum(1 for t in bill_txs if t.date.day <= due_day)
    # No bill SMS: extract_features falls back to the paid stamp on the bill photos
    bills_on_time = (on_time / len(bill_txs)) if bill_txs else None

    # 4. Recharge regularity index (1 - normalized std of inter-recharge days)
    recharges = [t for t in sorted_txs if t.type == "recharge"]
    if len(recharges) >= 2:
        intervals = [
            (recharges[i].date - recharges[i - 1].date).total_seconds() / 86400.0
            for i in range(1, len(recharges))
        ]
        mean_int = float(np.mean(intervals))
        std_int = float(np.std(intervals))
        cv = (std_int / mean_int) if mean_int > 0 else 0.0
        recharge_regularity = max(0.0, min(1.0, 1.0 - cv))
    else:
        recharge_regularity = None  # too few recharges to measure regularity

    # 5. Savings ratio (savings out / total income in)
    total_income = sum(inflow_series)
    total_savings = sum(t.amount_bdt for t in sorted_txs if t.type == "savings")
    savings_ratio = (total_savings / total_income) if total_income > 0 else 0.0

    # 6. Remittance frequency (sends_money_home = 1 if remittance or family send-money in >= 50% of active months)
    remittance_txs = [t for t in sorted_txs if t.type == "remittance" or is_family_transfer(t)]
    remittance_months = {t.date.strftime("%Y-%m") for t in remittance_txs}
    remittance_month_ratio = len(remittance_months) / max(1, len(all_months))
    sends_money_home = 1.0 if remittance_month_ratio >= 0.5 else 0.0

    # 7. Loan to income ratio
    loan_to_income = (
        (requested_amount_bdt / monthly_inflow_bdt)
        if (requested_amount_bdt is not None and monthly_inflow_bdt > 0)
        else None
    )

    # 8. Assemble raw feature dict and apply empirical range clipping
    raw_dict: dict[str, float | None] = {
        "monthly_inflow_bdt": monthly_inflow_bdt,
        "income_volatility": income_volatility,
        "months_on_wallet": effective_months,
        "txn_per_month": txn_per_month,
        "bills_on_time": bills_on_time,
        "recharge_regularity": recharge_regularity,
        "savings_ratio": savings_ratio,
        "sends_money_home": sends_money_home,
        "bhorsha_score": None,  # Provided by Bhorsha module if needed
        "loan_to_income": loan_to_income,
    }

    clipped_dict: dict[str, float | None] = {}
    for fname in FEATURE_NAMES:
        val = raw_dict.get(fname)
        clipped_dict[fname] = clip_feature_value(fname, val, ranges)

    return FeatureExtractionResult(
        features=clipped_dict,
        needs_bhorsha=False,
        months_on_wallet=effective_months,
        total_transactions=total_txns,
    )

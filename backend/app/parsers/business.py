"""Business health and self-declared income from khata pages and merchant payment SMS.

Khata pages and farm forecasts are the borrower's own records, so they count at half value and can
only add to what the wallet proves. Any score that relied on them goes to a human reviewer.
"""

import json
from collections import defaultdict
from typing import Any

from pydantic import BaseModel, Field

from app.parsers.sms import CUSTOMER_PAYMENT, Transaction, find_date, normalize_bangla_digits

SELF_DECLARED_WEIGHT = 0.5
SELF_DECLARED_FLAG = "self_declared_income"
DAYS_PER_MONTH = 30.4375


class BusinessHealth(BaseModel):
    """Shop metrics. Customer names are counted, never kept."""

    khata_pages: int = 0
    khata_entries: int = 0
    customers: int = 0
    collections_bdt: float = Field(default=0.0, description="Payments received in the khata")
    credit_given_bdt: float = Field(default=0.0, description="Goods given on credit in the khata")
    outstanding_bdt: float = Field(default=0.0, description="Credit customers have not paid back")
    collection_rate: float | None = Field(
        default=None, description="Collections / credit given, max 1"
    )
    largest_debtor_share: float | None = Field(
        default=None, description="Share owed by one customer"
    )
    monthly_collections_bdt: float = 0.0
    digital_sales_bdt: float = Field(
        default=0.0, description="Customer payments seen in merchant SMS"
    )
    digital_sales_count: int = 0


def _checked(page: dict[str, Any]) -> bool:
    """A khata photo read by AI alone does not count; saving the page in the app sets this to 1."""
    try:
        return float(page.get("confidence", 1.0)) >= 0.8
    except (TypeError, ValueError):
        return False


def _entries(page: dict[str, Any]) -> list[dict[str, Any]]:
    """Usable rows of a page; the borrower may have edited them, so nothing is trusted."""
    rows = []
    for raw in page.get("entries") or []:
        if not isinstance(raw, dict) or raw.get("direction") not in ("in", "out"):
            continue
        try:
            amount = float(raw.get("amount_bdt") or 0)
        except (TypeError, ValueError):
            continue
        if 0 < amount < 10_000_000:
            rows.append(
                {
                    "customer": str(raw.get("customer_name") or "").strip().lower(),
                    "amount": amount,
                    "direction": raw["direction"],
                    "date": find_date(normalize_bangla_digits(str(raw.get("date") or ""))),
                }
            )
    return rows


def _monthly(pages: list[list[dict[str, Any]]]) -> float:
    """Collections per month. Never extrapolates: less than a month of dates counts as a month."""
    received = [[e for e in page if e["direction"] == "in"] for page in pages]
    dates = [e["date"] for page in pages for e in page if e["date"]]
    if dates:
        months = max(1.0, (max(dates) - min(dates)).days / DAYS_PER_MONTH)
        # an undated line belongs to the period of its page; pages with no date at all are skipped
        dated = [page for page in pages if any(e["date"] for e in page)]
        total = sum(e["amount"] for page in dated for e in page if e["direction"] == "in")
        return float(total / months)
    totals = [sum(e["amount"] for e in page) for page in received]
    return float(sum(totals) / len(totals)) if totals else 0.0


def business_health(
    transactions: list[Transaction], documents: list[dict[str, Any]] | None
) -> BusinessHealth | None:
    """Metrics for a shopkeeper, or None when there is no khata page or merchant payment."""
    unique: dict[str, list[dict[str, Any]]] = {}
    for doc in documents or []:
        if doc.get("document_type") == "khata_page" and _checked(doc):
            rows = _entries(doc)
            if rows:  # the same page photographed twice counts once
                unique[json.dumps(rows, default=str, sort_keys=True)] = rows
    pages = list(unique.values())
    sales = [t for t in transactions if t.direction == "in" and t.counterparty == CUSTOMER_PAYMENT]
    if not pages and not sales:
        return None

    rows = [e for page in pages for e in page]
    collected = sum(e["amount"] for e in rows if e["direction"] == "in")
    credit = sum(e["amount"] for e in rows if e["direction"] == "out")
    balance: dict[str, float] = defaultdict(float)
    for e in rows:
        balance[e["customer"]] += e["amount"] if e["direction"] == "out" else -e["amount"]
    owed = [v for v in balance.values() if v > 0]
    return BusinessHealth(
        khata_pages=len(pages),
        khata_entries=len(rows),
        customers=len([name for name in balance if name]),
        collections_bdt=round(collected, 2),
        credit_given_bdt=round(credit, 2),
        outstanding_bdt=round(sum(owed), 2),
        collection_rate=round(min(1.0, collected / credit), 4) if credit else None,
        largest_debtor_share=round(max(owed) / sum(owed), 4) if owed else None,
        monthly_collections_bdt=round(_monthly(pages), 2),
        digital_sales_bdt=round(sum(t.amount_bdt for t in sales), 2),
        digital_sales_count=len(sales),
    )


def apply_declared_income(
    features: dict[str, Any], insights: dict[str, Any], amount_bdt: float | None = None
) -> dict[str, Any]:
    """Features with khata and farm income merged in.

    The larger of the two is used, not the sum: shop takings are often cashed in to the wallet, so
    adding them would count the same money twice. Safe to call again on its own output.
    """
    wallet = insights.get("wallet_inflow_bdt")
    declared = SELF_DECLARED_WEIGHT * (
        float((insights.get("business") or {}).get("monthly_collections_bdt") or 0)
        + float((insights.get("farm") or {}).get("monthly_income_bdt") or 0)
    )
    out = dict(features)
    used = declared > float(wallet or 0)
    insights[SELF_DECLARED_FLAG] = used
    out["monthly_inflow_bdt"] = round(declared, 2) if used else wallet
    if amount_bdt and out["monthly_inflow_bdt"]:
        out["loan_to_income"] = round(float(amount_bdt) / float(out["monthly_inflow_bdt"]), 4)
    elif not out["monthly_inflow_bdt"]:
        out["loan_to_income"] = None
    return out

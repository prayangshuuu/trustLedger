"""Loan size and repayments the borrower already has.

The figure is the borrower's own word. Only a lender can check it against the credit bureau (CIB).
"""

from typing import Any

from app.core.schedule import INSTALLMENTS

# Largest e-loan a bank may offer in Bangladesh (May 2026 circular)
MAX_LOAN_BDT = 50_000
# Above this share of income, a person decides. Our choice, for the lender to set.
MAX_DEBT_SHARE = 0.5


def debt_check(
    amount_bdt: float, existing_monthly_bdt: int | None, loan_to_income: float | None
) -> dict[str, Any] | None:
    """Share of monthly income that all repayments would take, and whether a person must decide."""
    if existing_monthly_bdt is None:
        return None
    share = None
    if loan_to_income and amount_bdt > 0:
        income = amount_bdt / loan_to_income
        share = round((existing_monthly_bdt + amount_bdt / INSTALLMENTS) / income, 4)
    heavy = existing_monthly_bdt > 0 and (share is None or share > MAX_DEBT_SHARE)
    return {"existing_monthly_bdt": existing_monthly_bdt, "share": share, "heavy": heavy}

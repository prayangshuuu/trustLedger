"""When instalments are due: monthly, or after the harvest for rice farmers."""

import calendar
from datetime import date, timedelta
from typing import Any

INSTALLMENTS = 3
INTERVAL_DAYS = 30
MAX_WAIT_DAYS = 215  # about 7 months, the longest gap between two rice harvests


def _add_months(day: date, months: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def build_schedule(
    amount: float, start: date, harvest_month: str | None = None
) -> tuple[list[dict[str, Any]], bool]:
    """Instalments as {due_date, amount_bdt}, and whether they wait for a harvest (YYYY-MM)."""
    due = [start + timedelta(days=INTERVAL_DAYS * (i + 1)) for i in range(INSTALLMENTS)]
    seasonal = False
    if harvest_month:
        year, month = map(int, harvest_month.split("-"))
        first = _add_months(date(year, month, 1), 1)  # crop is cut and sold during the month
        if due[0] < first <= start + timedelta(days=MAX_WAIT_DAYS):
            due = [_add_months(first, i) for i in range(INSTALLMENTS)]
            seasonal = True
    part = round(amount / INSTALLMENTS, 2)
    parts = [part] * (INSTALLMENTS - 1) + [round(amount - part * (INSTALLMENTS - 1), 2)]
    return [
        {"due_date": d.isoformat(), "amount_bdt": p} for d, p in zip(due, parts, strict=True)
    ], seasonal

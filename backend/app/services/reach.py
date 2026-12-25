"""How far lending reaches the adults without an account, division by division."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import DecisionRecord, User

DATA = Path(__file__).resolve().parents[1] / "data" / "reach.json"


@lru_cache(maxsize=1)
def reach_data() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(DATA.read_text())
    return data


def reach_by_division(db: Session) -> dict[str, Any]:
    """Approved borrowers who had no bank account, against the adults who have none.

    Account ownership is only published nationally, so each division gets the national rate.
    """
    data = reach_data()
    rate = data["adult_share"] * (1 - data["account_ownership"])
    scored: dict[str, set[str]] = {}
    approved: dict[str, set[str]] = {}
    rows = db.execute(
        select(User.division, User.id, DecisionRecord.approved, User.has_bank_account).join(
            User, DecisionRecord.user_id == User.id
        )
    )
    for division, user_id, ok, has_account in rows:
        if has_account:
            continue
        scored.setdefault(division, set()).add(user_id)
        if ok:
            approved.setdefault(division, set()).add(user_id)
    divisions = []
    for name, people in data["population"].items():
        without = round(people * rate, -3)
        reached = len(approved.get(name, ()))
        divisions.append(
            {
                "division": name,
                "population": people,
                "adults_without_account": int(without),
                "applicants_without_account": len(scored.get(name, ())),
                "approved_without_account": reached,
                "approved_per_million": round(reached / without * 1e6, 2),
            }
        )
    divisions.sort(key=lambda d: -d["adults_without_account"])
    return {
        "year": data["year"],
        "adults_without_account": sum(d["adults_without_account"] for d in divisions),
        "approved_without_account": sum(d["approved_without_account"] for d in divisions),
        "divisions": divisions,
        "sources": data["sources"],
        "note": "Account ownership is the national rate; Findex publishes no division figures.",
    }

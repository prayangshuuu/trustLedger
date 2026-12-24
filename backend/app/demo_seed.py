"""Synthetic demo data: 3 personas and an optional notebook-style population.

Personas (always):
1. Moon: 24, garment worker in Ashulia, pays every bill on time, no bank account.
2. Student: 21, student and freelancer in Dhaka, regular recharges, Bhorsha done.
3. Homemaker: 28, rural homemaker in Chattogram, zero wallet history, Bhorsha only.

Optional synthetic population generated with the same formulas as the
training notebook so the lender dashboard has realistic distributions. All data is synthetic.
"""

import hashlib
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from functools import partial
from typing import Any

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.decision import score_applicant
from app.core.second_opinion import second_opinion
from app.db.models import Application, AuditLog, Consent, FeatureSnapshot, Repayment, User
from app.db.session import get_session_factory, init_db
from app.parsers.business import SELF_DECLARED_FLAG, apply_declared_income, business_health
from app.services.decisions import fairness_check, persist_decision

DIVISIONS = [
    "Dhaka",
    "Chattogram",
    "Khulna",
    "Rajshahi",
    "Barishal",
    "Sylhet",
    "Rangpur",
    "Mymensingh",
]
DIVISION_WEIGHTS = [0.30, 0.18, 0.11, 0.12, 0.06, 0.07, 0.09, 0.07]

PERSONAS: list[dict[str, Any]] = [
    {
        "name": "Moon",
        "phone": "+8801711000001",
        "gender": "F",
        "region": "urban",
        "division": "Dhaka",
        "consents": ["sms", "bills", "recharge", "ocr"],
        "features": {
            "monthly_inflow_bdt": 14000.0,
            "income_volatility": 0.10,
            "months_on_wallet": 30.0,
            "txn_per_month": 18.0,
            "bills_on_time": 0.97,
            "recharge_regularity": 0.90,
            "savings_ratio": 0.04,
            "sends_money_home": 1.0,
            "bhorsha_score": None,
            "loan_to_income": 4.0,
        },
        "source_summary": "Wallet SMS history + DESCO electricity bills",
        "amount": 15000.0,
        "repayments": [2500.0, 2500.0],
    },
    {
        "name": "Student",
        "phone": "+8801811000002",
        "gender": "M",
        "region": "urban",
        "division": "Dhaka",
        "consents": ["sms", "recharge", "bhorsha"],
        "features": {
            "monthly_inflow_bdt": 8500.0,
            "income_volatility": 0.20,
            "months_on_wallet": 14.0,
            "txn_per_month": 22.0,
            "bills_on_time": 0.88,
            "recharge_regularity": 0.95,
            "savings_ratio": 0.02,
            "sends_money_home": 0.0,
            "bhorsha_score": 72.0,
            "loan_to_income": 2.0,
        },
        "source_summary": "Wallet SMS history + airtime recharges + Bhorsha",
        "amount": 5000.0,
        "repayments": [1000.0],
    },
    {
        "name": "Homemaker",
        "phone": "+8801911000003",
        "gender": "F",
        "region": "rural",
        "division": "Chattogram",
        "consents": ["bhorsha"],
        "features": {
            "monthly_inflow_bdt": None,
            "income_volatility": None,
            "months_on_wallet": None,
            "txn_per_month": None,
            "bills_on_time": None,
            "recharge_regularity": None,
            "savings_ratio": None,
            "sends_money_home": None,
            "bhorsha_score": 78.0,
            "loan_to_income": None,
        },
        "source_summary": "Bhorsha psychometric chat only (zero history)",
        "amount": 8000.0,
        "repayments": [],
    },
    {
        # Brand-new user: no wallet history and no Bhorsha yet. The app walks her through Bhorsha.
        "name": "Newcomer",
        "phone": "+8801611000004",
        "gender": "F",
        "region": "rural",
        "division": "Rangpur",
        "consents": [],
        "features": None,
        "source_summary": "",
        "amount": 5000.0,
        "repayments": [],
    },
]


DRAFT_HOURS = 2  # abandoned drafts on a shared demo login are cleared after this
SHOP = "shopkeeper"  # only ever a case for the sample loan officer


def hash_phone(phone: str) -> str:
    """SHA-256 fingerprint of a phone number (raw numbers are never stored)."""
    return hashlib.sha256(phone.encode("utf-8")).hexdigest()


def _create_scored_user(
    session: Session,
    phone_hash: str,
    gender: str,
    region: str,
    division: str,
    features: dict[str, Any],
    consents: list[str],
    amount: float,
    source_summary: str,
    has_bank_account: bool = False,
    has_salary_slip: bool = False,
    repayments: list[tuple[float, bool]] | None = None,
    audit_meta: dict[str, Any] | None = None,
    status: str | None = None,
) -> User:
    user = User(
        phone_hash=phone_hash,
        gender=gender,
        region=region,
        division=division,
        has_bank_account=has_bank_account,
        has_salary_slip=has_salary_slip,
    )
    session.add(user)
    session.flush()
    for src in consents:
        session.add(Consent(user_id=user.id, source=src))
    session.add(FeatureSnapshot(user_id=user.id, features=features, source_summary=source_summary))

    group = f"{gender}_{region}"
    decision = score_applicant(features, group=group)
    fairness = fairness_check(decision, group, features)
    record = persist_decision(
        session,
        decision,
        features=features,
        user=user,
        amount_bdt=amount,
        fairness=fairness,
        status=status,
        event="demo_seed_scored",
        extra_audit={"demo": True, **(audit_meta or {})},
    )
    if record.application_id and record.approved:
        for amt, on_time in repayments or []:
            session.add(
                Repayment(application_id=record.application_id, amount_bdt=amt, on_time=on_time)
            )
    return user


def _remove_existing(session: Session, phone_hash: str) -> None:
    existing = session.scalars(select(User).where(User.phone_hash == phone_hash)).first()
    if existing:
        session.delete(existing)
        session.flush()


def _create_persona(session: Session, p: dict[str, Any], phone_hash: str) -> User:
    if p["features"] is None:
        user = User(
            phone_hash=phone_hash,
            gender=p["gender"],
            region=p["region"],
            division=p["division"],
        )
        session.add(user)
        session.flush()
        return user
    user = _create_scored_user(
        session,
        phone_hash=phone_hash,
        gender=p["gender"],
        region=p["region"],
        division=p["division"],
        features=p["features"],
        consents=p["consents"],
        amount=p["amount"],
        source_summary=p["source_summary"],
        repayments=[(a, True) for a in p["repayments"]],
        audit_meta={"persona": p["name"]},
    )
    session.add(
        AuditLog(
            user_id=user.id,
            event="demo_persona_seeded",
            entity_type="user",
            entity_id=user.id,
            details={"persona": p["name"], "demo": True},
        )
    )
    return user


def demo_login_user(session: Session, key: str) -> str:
    """Return the user id behind a one-click demo login, creating the persona on first use."""
    persona = next(p for p in PERSONAS if p["name"].lower() == key)
    user_id = _ensure(
        session, _login_fingerprint(key), lambda phone: _create_persona(session, persona, phone)
    )
    # Visitors share this borrower: clear drafts they left, but not one somebody may still be on
    session.execute(
        delete(Application).where(
            Application.user_id == user_id,
            Application.status == "draft",
            Application.created_at < datetime.now(UTC) - timedelta(hours=DRAFT_HOURS),
        )
    )
    session.commit()
    return user_id


def _login_fingerprint(key: str) -> str:
    # Not a phone number, so a demo login can never resolve to a registered borrower
    return hash_phone(f"demo-login:{key}")


def _ensure(session: Session, fingerprint: str, create: Callable[[str], User]) -> str:
    find = select(User.id).where(User.phone_hash == fingerprint)
    user_id = session.scalar(find)
    if user_id is None:
        try:
            user_id = create(fingerprint).id
            session.commit()
        except IntegrityError:  # a simultaneous click created it first
            session.rollback()
            user_id = session.scalars(find).one()
    return user_id


def restore_missing_personas(session: Session) -> None:
    """Bring back personas removed with "delete my data", so the demo never runs out."""
    for p in PERSONAS:
        _ensure(session, hash_phone(p["phone"]), partial(_create_persona, session, p))


def demo_login_fingerprints() -> list[str]:
    return [_login_fingerprint(key) for key in (*(p["name"].lower() for p in PERSONAS), SHOP)]


def prepare_officer_demo(session: Session) -> None:
    """Give the sample loan officer cases to open, including one that needs a human review."""
    _ensure(session, _login_fingerprint(SHOP), partial(_create_shop_case, session))
    if not get_settings().DEMO_MODE:  # demo mode already has seeded applicants
        for p in PERSONAS:
            demo_login_user(session, p["name"].lower())


def _create_shop_case(session: Session, fingerprint: str) -> User:
    """A shopkeeper whose income comes from khata pages, scored like a real application."""
    today = datetime.now(UTC).date()
    rows = [  # days ago, customer, taka, direction
        (58, "A", 4200, "out"), (52, "B", 3600, "out"), (45, "A", 4200, "in"),
        (40, "C", 9800, "out"), (33, "B", 3600, "in"), (27, "C", 9000, "in"),
        (21, "D", 7400, "out"), (15, "A", 8600, "out"), (9, "D", 6200, "in"),
        (3, "A", 8600, "in"),
    ]  # fmt: skip
    entries = [
        {
            "customer_name": name,
            "amount_bdt": amount,
            "direction": direction,
            "date": (today - timedelta(days=days)).isoformat(),
        }
        for days, name, amount, direction in rows
    ]
    shop = business_health([], [{"document_type": "khata_page", "entries": entries}])
    amount = 12000.0
    insights: dict[str, Any] = {
        "business": shop.model_dump() if shop else None,
        "wallet_inflow_bdt": 6500.0,
    }
    wallet = {
        "monthly_inflow_bdt": 6500.0,
        "income_volatility": 0.24,
        "months_on_wallet": 16.0,
        "txn_per_month": 21.0,
        "bills_on_time": 0.9,
        "recharge_regularity": 0.85,
        "savings_ratio": 0.03,
        "sends_money_home": 0.0,
        "bhorsha_score": None,
    }
    features = apply_declared_income(wallet, insights, amount)
    p_repay = score_applicant(features, group="M_rural").p_repay
    return _create_scored_user(
        session,
        phone_hash=fingerprint,
        gender="M",
        region="rural",
        division="Rajshahi",
        features=features,
        consents=["sms", "bills", "recharge", "ocr"],
        amount=amount,
        source_summary="Wallet SMS history + khata page",
        status="needs_review",  # self-declared income always goes to a person
        audit_meta={
            "persona": "Shopkeeper",
            "insights": insights,
            "second_opinion": second_opinion(features, p_repay),
            "data_quality": {"confidence": 0.8, "flags": [SELF_DECLARED_FLAG]},
        },
    )


def seed_demo_personas(session: Session | None = None) -> list[User]:
    """Seed the 3 demo personas. Idempotent: existing personas are replaced."""
    should_close = session is None
    if session is None:
        init_db()
        session = get_session_factory()()
    try:
        users: list[User] = []
        for p in PERSONAS:
            p_hash = hash_phone(p["phone"])
            _remove_existing(session, p_hash)
            users.append(_create_persona(session, p, p_hash))
        session.commit()
        for u in users:
            session.refresh(u)
        session.expunge_all()
        return users
    finally:
        if should_close:
            session.close()


def _sig(x: np.ndarray) -> np.ndarray:
    return np.asarray(1.0 / (1.0 + np.exp(-x)))


def generate_population(n: int, seed: int = 7) -> list[dict[str, Any]]:
    """Synthetic applicants using the notebook's generator formulas (simplified occupations)."""
    rng = np.random.default_rng(seed)
    occ_income = {
        "garment_worker": 13000,
        "gig_rider": 18000,
        "student": 6000,
        "homemaker": 4000,
        "small_trader": 20000,
        "farmer": 12000,
        "salaried": 30000,
    }
    occ_vol = {
        "garment_worker": 0.12,
        "gig_rider": 0.40,
        "student": 0.30,
        "homemaker": 0.35,
        "small_trader": 0.35,
        "farmer": 0.60,
        "salaried": 0.08,
    }
    rows: list[dict[str, Any]] = []
    for i in range(n):
        gender = str(rng.choice(["F", "M"]))
        region = str(rng.choice(["rural", "urban"], p=[0.6, 0.4]))
        division = str(rng.choice(DIVISIONS, p=DIVISION_WEIGHTS))
        if gender == "F":
            occ_p = {
                "garment_worker": 0.30,
                "homemaker": 0.25,
                "student": 0.12,
                "small_trader": 0.10,
                "salaried": 0.10,
                "farmer": 0.08,
                "gig_rider": 0.05,
            }
        else:
            occ_p = {
                "garment_worker": 0.15,
                "homemaker": 0.01,
                "student": 0.12,
                "small_trader": 0.20,
                "salaried": 0.17,
                "farmer": 0.15,
                "gig_rider": 0.20,
            }
        if region == "rural":
            occ_p["farmer"] *= 2.5
            occ_p["salaried"] *= 0.5
            occ_p["gig_rider"] *= 0.5
        w = np.array(list(occ_p.values()))
        occ = str(rng.choice(list(occ_p), p=w / w.sum()))
        trait = float(rng.normal())
        income = (
            occ_income[occ] * float(rng.lognormal(0, 0.35)) * (0.78 if region == "rural" else 1)
        )
        months = float(rng.integers(0, 25 if occ == "homemaker" else 61))
        months = float(np.floor(months * (0.8 if region == "rural" else 1)))
        no_history = months < 3
        loan_income = float(rng.uniform(2, 8))
        feats: dict[str, Any] = {
            "monthly_inflow_bdt": round(income),
            "income_volatility": round(
                float(np.clip(occ_vol[occ] + rng.normal(0, 0.06), 0.02, 1.2)), 3
            ),
            "months_on_wallet": months,
            "txn_per_month": float(rng.poisson(max(1.0, 4 + income / 2500 + months / 10))),
            "bills_on_time": round(
                float(_sig(np.array(1.3 + 1.1 * trait + rng.normal(0, 0.5)))), 3
            ),
            "recharge_regularity": round(
                float(_sig(np.array(0.8 + 0.7 * trait + rng.normal(0, 0.6)))), 3
            ),
            "savings_ratio": round(
                float(np.clip(0.06 + 0.04 * trait + rng.normal(0, 0.03), 0, 0.6)), 3
            ),
            "sends_money_home": float(
                rng.random() < float(_sig(np.array(-0.6 + 0.5 * trait + (occ == "garment_worker"))))
            ),
            "bhorsha_score": None,
            "loan_to_income": round(loan_income, 2),
        }
        if no_history:
            for k in (
                "txn_per_month",
                "bills_on_time",
                "recharge_regularity",
                "savings_ratio",
                "sends_money_home",
            ):
                feats[k] = None
        if no_history or rng.random() < 0.3:
            feats["bhorsha_score"] = round(
                float(np.clip(50 + 13 * trait + rng.normal(0, 8), 0, 100)), 1
            )
        p_bank = float(
            _sig(
                np.array(
                    -1.2
                    + 2.2 * (occ == "salaried")
                    + 0.9 * (region == "urban")
                    + 0.6 * (gender == "M")
                    + 0.4 * np.log(income / 15000)
                )
            )
        )
        slip_p = 0.9 if occ == "salaried" else 0.2 if occ == "garment_worker" else 0.02
        logit = (
            -1.75
            - 1.15 * trait
            + 1.3 * feats["income_volatility"]
            + 0.22 * (loan_income - 5)
            - 0.35 * np.log(income / 15000)
            + rng.normal(0, 0.4)
        )
        repaid = not (rng.random() < float(_sig(np.array(logit))))
        rows.append(
            {
                "phone_hash": hashlib.sha256(f"synthetic-{seed}-{i}".encode()).hexdigest(),
                "gender": gender,
                "region": region,
                "division": division,
                "features": feats,
                "has_bank_account": bool(rng.random() < p_bank),
                "has_salary_slip": bool(rng.random() < slip_p),
                "repaid": repaid,
                "amount": round(loan_income * income / 100) * 100,
            }
        )
    return rows


def seed_population(session: Session, n: int = 400, seed: int = 7) -> int:
    """Add n synthetic applicants (replacing a previous run with the same seed)."""
    rows = generate_population(n, seed)
    for row in rows:
        _remove_existing(session, row["phone_hash"])
        consents = ["sms", "bills", "recharge"] if row["features"]["months_on_wallet"] >= 3 else []
        if row["features"]["bhorsha_score"] is not None:
            consents.append("bhorsha")
        _create_scored_user(
            session,
            phone_hash=row["phone_hash"],
            gender=row["gender"],
            region=row["region"],
            division=row["division"],
            features=row["features"],
            consents=consents,
            amount=float(row["amount"]),
            source_summary="Synthetic population (notebook generator)",
            has_bank_account=row["has_bank_account"],
            has_salary_slip=row["has_salary_slip"],
            repayments=[(row["amount"] / 6, row["repaid"])],
            audit_meta={"synthetic_population": True},
        )
    session.commit()
    return len(rows)

"""Khata, bill-only and farm income reach the score, at half value and with human review."""

from datetime import UTC, date, datetime

import httpx
import pytest
from app.config import Settings
from app.core.fairness import division_gap
from app.core.second_opinion import second_opinion
from app.db.base import Base
from app.db.models import Application, AuditLog, FeatureSnapshot, User
from app.db.session import create_app_engine, get_db
from app.farm import satellite
from app.farm.cashflow import assess_season, forecast, latest_season
from app.main import create_app
from app.parsers.business import business_health
from app.parsers.features import extract_features
from app.parsers.printed_text import check_khata
from app.parsers.sms import CUSTOMER_PAYMENT, Transaction, parse_sms
from app.privacy.consent import grant_consent, revoke_consent
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

BILL = {"document_type": "utility_bill", "amount_bdt": 1200, "due_date": "2026-11-20", "paid": True}


def khata(*rows: tuple[str, float, str, str | None]) -> dict:
    keys = ("customer_name", "amount_bdt", "direction", "date")
    return {
        "document_type": "khata_page",
        "entries": [dict(zip(keys, r, strict=True)) for r in rows],
    }


PAGE = khata(
    ("Rahim", 9000, "out", "01/10/2026"),
    ("Karim", 3000, "out", "05/10/2026"),
    ("Rahim", 30000, "in", "20/10/2026"),
)


@pytest.fixture
def env():
    engine = create_app_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    user = User(phone_hash="h", gender="M", region="rural", division="Rajshahi")
    db.add(user)
    db.commit()
    yield TestClient(app), db, user.id
    db.close()


def test_shop_metrics() -> None:
    b = business_health([], [PAGE, PAGE])  # the same page twice counts once
    assert b is not None
    assert (b.khata_pages, b.customers) == (1, 2)
    assert b.monthly_collections_bdt == 30000
    assert b.outstanding_bdt == 3000  # Rahim overpaid; Karim still owes
    assert b.largest_debtor_share == 1.0
    assert "rahim" not in b.model_dump_json().lower()


def test_unchecked_khata_photo_never_counts() -> None:
    read_by_ai = check_khata({**PAGE, "confidence": 0.95}, None)
    assert read_by_ai["confidence"] <= 0.5
    assert [e["date"] for e in read_by_ai["entries"]] == [None] * 3
    assert business_health([], [read_by_ai]) is None
    saved = {**PAGE, "confidence": 1.0}  # what the app sends once the borrower has saved the page
    assert business_health([], [saved]).monthly_collections_bdt == 30000


def test_undated_line_counts_with_its_page() -> None:
    page = khata(("A", 100, "in", "01/10/2026"), ("B", 50, "in", None))
    assert business_health([], [page]).monthly_collections_bdt == 150


def test_undated_pages_are_averaged_not_summed() -> None:
    pages = [khata(("A", 1000, "in", None)), khata(("B", 3000, "in", None))]
    assert business_health([], pages).monthly_collections_bdt == 2000


def test_edited_rows_cannot_break_the_metrics() -> None:
    bad = khata(("A", -5, "in", None), ("B", "abc", "in", None), ("C", 10, "sideways", None))
    assert business_health([], [bad, {"document_type": "khata_page", "entries": ["x"]}]) is None


def test_customer_payment_sms_is_income() -> None:
    t = parse_sms(
        "You have received payment Tk 500.00 from 01711998877. TrxID AB12CD34 on 01/10/2026"
    )
    assert (t.direction, t.type, t.counterparty) == ("in", "income", CUSTOMER_PAYMENT)
    assert business_health([t], None).digital_sales_bdt == 500


def test_bill_only_applicant_keeps_the_bill_but_still_needs_the_interview() -> None:
    r = extract_features([], ocr_bills=[BILL])
    assert r.features["bills_on_time"] > 0.99
    assert r.features["monthly_inflow_bdt"] is None
    assert r.needs_bhorsha


def test_declared_income_is_halved_and_never_added_to_the_wallet() -> None:
    assert extract_features([], 15000, [PAGE]).features["monthly_inflow_bdt"] == 15000
    wallet = [
        Transaction(
            date=datetime(2026, m, 5, tzinfo=UTC), amount_bdt=40000, direction="in",
            type="income", raw_hash=str(m),
        )
        for m in range(4, 11)
    ]  # fmt: skip
    r = extract_features(wallet, 15000, [PAGE])
    assert r.features["monthly_inflow_bdt"] == 40000
    assert r.insights["self_declared_income"] is False


def test_bill_only_confirm_then_pipeline_asks_for_bhorsha(env) -> None:
    client, db, uid = env
    grant_consent(db, uid, "bills")
    r = client.post("/upload/confirm", json={"user_id": uid, "bill_records": [BILL]})
    assert r.status_code == 200, r.text
    assert r.json()["features"]["bills_on_time"] > 0.99
    assert client.post("/apply", json={"user_id": uid}).json()["status"] == "bhorsha_required"


def test_receipt_only_confirm_is_not_an_error(env) -> None:
    client, db, uid = env
    grant_consent(db, uid, "bills")
    receipt = {"document_type": "receipt", "amount_bdt": 100}
    r = client.post("/upload/confirm", json={"user_id": uid, "bill_records": [receipt]})
    assert r.status_code == 200
    assert r.json()["needs_bhorsha"] is True


def finish_interview(db, uid: str, score: float = 95.0) -> None:
    snap = db.scalars(
        select(FeatureSnapshot).where(FeatureSnapshot.user_id == uid)
        .order_by(FeatureSnapshot.created_at.desc())
    ).first()  # fmt: skip
    snap.features = {**snap.features, "bhorsha_score": score}
    db.commit()


def test_khata_income_changes_the_score_and_forces_review(env) -> None:
    client, db, uid = env
    for source in ("bills", "bhorsha"):
        grant_consent(db, uid, source)

    def score(records: list[dict]) -> dict:
        client.post("/upload/confirm", json={"user_id": uid, "bill_records": records})
        finish_interview(db, uid)
        return client.post("/apply", json={"user_id": uid, "amount_bdt": 15000}).json()

    plain, with_khata = score([BILL]), score([BILL, PAGE])
    assert with_khata["decision"]["score"] != plain["decision"]["score"]
    assert with_khata["features"]["monthly_inflow_bdt"] == 15000
    assert with_khata["status"] == "needs_review"
    assert plain["status"] != "needs_review"

    direct = client.post("/score", json={"user_id": uid, "amount_bdt": 15000})
    assert direct.status_code == 200
    statuses = db.scalars(select(Application.status)).all()
    assert statuses.count("needs_review") == 2  # the direct route is reviewed too
    audit = db.scalars(select(AuditLog).where(AuditLog.event == "agent_decision")).all()
    assert audit[-1].details["insights"]["business"]["monthly_collections_bdt"] == 30000


# ---- farm --------------------------------------------------------------------------------

GOOD = {2023: [0.2, 0.3, 0.5], 2024: [0.2, 0.3, 0.6], 2025: [0.2, 0.3, 0.5], 2026: [0.2, 0.3, 0.45]}


def test_season_verdicts() -> None:
    seen = assess_season("boro", GOOD, 2026)
    assert (seen.status, seen.yield_index) == ("seen", 0.9)
    assert assess_season("boro", {**GOOD, 2026: [0.1, 0.12, 0.2]}, 2026).status == "not_seen"
    assert assess_season("boro", {**GOOD, 2026: [0.70, 0.72, 0.71]}, 2026).status == "not_seen"
    assert assess_season("boro", {**GOOD, 2026: [0.4]}, 2026).status == "cloudy"


def test_only_seen_crops_earn_and_year_wraps() -> None:
    today = date(2026, 12, 25)
    unseen = assess_season("aman", {}, 2025)
    f = forecast(100, [assess_season("boro", GOOD, 2026), unseen], today)
    assert [m.month for m in f.months if m.income_bdt] == ["2027-05"] == [f.repay_after]
    assert f.months[0].month == "2027-01" and f.months[-1].month == "2027-12"
    assert f.monthly_income_bdt == pytest.approx(100 * 26.3 * 30 * 0.9 / 12, abs=0.01)
    assert forecast(100, [unseen], today).monthly_income_bdt == 0
    assert latest_season("aman", today) == 2025
    assert latest_season("boro", today) == 2026


FARM = {"latitude": 24.851234, "longitude": 89.371234, "area_decimal": 300, "crops": ["boro"]}


def test_farm_needs_consent_counts_half_and_stops_when_revoked(env, monkeypatch) -> None:
    client, db, uid = env
    asked = []

    def fake(lat, lon, window, years):
        asked.append((lat, lon))
        return dict(zip(years, GOOD.values(), strict=True))

    monkeypatch.setattr("app.farm.cashflow.season_ndvi", fake)
    body = {"user_id": uid, **FARM}
    assert client.post("/farm/assess", json=body).status_code == 403
    grant_consent(db, uid, "farm")
    grant_consent(db, uid, "bhorsha")
    monthly = client.post("/farm/assess", json=body).json()["monthly_income_bdt"]
    assert asked == [(24.851, 89.371)]
    snap = db.scalars(select(FeatureSnapshot)).first()
    assert snap.features["monthly_inflow_bdt"] == pytest.approx(monthly / 2, abs=0.01)
    assert "24.85" not in str(snap.insights)

    assert client.post("/apply", json={"user_id": uid}).json()["status"] == "bhorsha_required"
    finish_interview(db, uid)
    assert client.post("/apply", json={"user_id": uid}).json()["status"] == "needs_review"
    revoke_consent(db, uid, "farm")
    after = client.post("/apply", json={"user_id": uid}).json()
    assert after["features"]["monthly_inflow_bdt"] is None


def test_satellite_failures_become_503(env, monkeypatch) -> None:
    client, db, uid = env
    grant_consent(db, uid, "farm")
    satellite.season_ndvi.cache_clear()

    def down(*args, **kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr("app.farm.satellite.httpx.get", down)
    assert client.post("/farm/assess", json={"user_id": uid, **FARM}).status_code == 503
    monkeypatch.setattr("app.farm.satellite.get_settings", lambda: Settings(NDVI_BASE_URL=""))
    assert client.post("/farm/assess", json={"user_id": uid, **FARM}).status_code == 503
    outside = {"user_id": uid, **FARM, "latitude": 51.5}
    assert client.post("/farm/assess", json=outside).status_code == 422


# ---- second model and divisions ------------------------------------------------------------


def test_second_opinion_flags_only_clear_conflicts() -> None:
    strong = {
        "monthly_inflow_bdt": 30000,
        "bills_on_time": 0.98,
        "bhorsha_score": 90,
        "savings_ratio": 0.15,
    }
    assert second_opinion(strong, 0.95)["agrees"] is True
    assert second_opinion(strong, 0.40)["clear_disagreement"] is True
    assert second_opinion(strong, 0.69)["clear_disagreement"] is False


def test_division_gap_separates_bias_from_chance() -> None:
    assert division_gap({"Dhaka": (60, 100), "Khulna": (52, 100)}) == (pytest.approx(0.08), True)
    assert division_gap({"Dhaka": (6000, 10000), "Khulna": (5200, 10000)})[1] is False
    assert division_gap({"Dhaka": (3, 4)}) == (0.0, True)

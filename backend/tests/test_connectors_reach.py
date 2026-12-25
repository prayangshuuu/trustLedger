"""Open banking, M-Pesa, reach figures, harvest schedule, cut-off policy and khata tables."""

from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import pytest
from app.config import Settings
from app.core.fairness import get_group_threshold
from app.core.fx import to_bdt
from app.core.schedule import build_schedule
from app.db.base import Base
from app.db.models import Application, AuditLog, DecisionRecord, User
from app.db.session import create_app_engine, get_db
from app.demo_seed import demo_login_user
from app.main import create_app
from app.parsers.business import business_health
from app.parsers.khata_grid import read_page, to_amount
from app.parsers.sms import Transaction, is_notice, parse_sms, parse_sms_batch
from app.privacy.consent import grant_consent
from app.services.reach import reach_by_division
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

KHATA = Path(__file__).resolve().parents[2] / "evals" / "khata" / "images"


@pytest.fixture
def env():
    engine = create_app_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    user = User(phone_hash="h", gender="F", region="rural", division="Khulna")
    db.add(user)
    db.commit()
    yield TestClient(app), db, user.id
    db.close()


# ---- M-Pesa ------------------------------------------------------------------------------

BALANCE = (
    " New M-PESA balance is Ksh1,200.00. Transaction cost, Ksh0.00. Get a bonus offer, dial *334#"
)


@pytest.mark.parametrize(
    ("body", "direction", "kind"),
    [
        ("You have received Ksh1,500.00 from JOHN DOE 0712345678 on 5/10/26 at 3:45 PM", "in", "income"),
        ("Ksh1,500.00 sent to JANE DOE 0712345678 on 5/10/26 at 3:45 PM.", "out", "transfer"),
        ("Ksh1,500.00 paid to CORNER SHOP. on 5/10/26 at 3:45 PM.", "out", "transfer"),
        ("Ksh1,500.00 sent to KPLC PREPAID for account 123 on 5/10/26 at 3:45 PM", "out", "bill"),
        ("You bought Ksh1,500.00 of airtime on 5/10/26 at 3:45 PM.", "out", "recharge"),
        ("on 5/10/26 at 3:45 PM Withdraw Ksh1,500.00 from 123 - AGENT", "out", "transfer"),
        ("Ksh1,500.00 transferred to M-Shwari account on 5/10/26 at 3:45 PM.", "out", "savings"),
        ("Ksh1,500.00 transferred from M-Shwari account on 5/10/26 at 3:45 PM.", "in", "transfer"),
    ],
)  # fmt: skip
def test_mpesa_messages(body: str, direction: str, kind: str) -> None:
    text = f"SJ51ABC2DE Confirmed. {body}{BALANCE}"
    assert not is_notice(text)
    t = parse_sms(text, use_llm_fallback=False)
    assert (t.direction, t.type, t.txn_id) == (direction, kind, "SJ51ABC2DE")
    assert t.amount_bdt == to_bdt(1500, "KES")
    assert t.date.date() == date(2026, 10, 5)
    assert "DOE" not in t.model_dump_json()
    assert len(parse_sms_batch([text, text], use_llm_fallback=False)) == 1


def test_mpesa_wording_seen_in_other_parsers() -> None:
    """Layouts found in open-source M-Pesa parsers, with invented names and codes."""

    def read(body: str):
        return parse_sms(f"SJ51ABC2DE Confirmed.{body}{BALANCE}", use_llm_fallback=False)

    cash = read("on 5/10/26 at 3:45 PMWithdraw Ksh1,500.00 from 123 - AGENT")
    assert (cash.direction, cash.type) == ("out", "transfer")
    assert (
        read(" Ksh1,500.00 paid to WATERFRONT GROCERS. on 5/10/26 at 3:45 PM.").type == "transfer"
    )
    assert (
        read(" Ksh1,500.00 paid to TOWN WATER for account 7 on 5/10/26 at 3:45 PM.").type == "bill"
    )
    kes = read(" KES 1,500.00 sent to SOME SHOP for account 7 on 5/10/26 at 3:45 PM")
    assert kes.amount_bdt == to_bdt(1500, "KES")
    balance = (
        "SJ51ABC2DE Confirmed . Your M-Shwari Deposit Account balance is Ksh1,400.17 ."
        "Transaction cost Ksh 0.00."
    )
    assert is_notice(balance)
    assert parse_sms_batch([balance], use_llm_fallback=False) == []


def test_unknown_currency_is_refused() -> None:
    with pytest.raises(ValueError, match="XYZ"):
        to_bdt(1, "XYZ")


# ---- open banking ------------------------------------------------------------------------


def bank_row(i: str, amount: str, text: str, currency: str = "BDT") -> dict:
    details = {
        "type": "SEPA", "description": text, "posted": "2026-10-05T00:00:00Z",
        "completed": "2026-10-05T00:00:00Z", "value": {"currency": currency, "amount": amount},
    }  # fmt: skip
    return {"id": i, "other_account": {"holder": {"name": "Secret Person"}}, "details": details}


BODY = {"bank_id": "rbs", "account_id": "123", "access_token": "tok-secret"}


def test_open_bank_reads_reviewable_transactions(env, monkeypatch, caplog) -> None:
    client, db, uid = env
    seen = {}

    def fake(url, **kw):
        seen.update(url=url, **kw)
        rows = [
            bank_row("1", "2000", "Salary Secret Person"),
            bank_row("2", "-10", "DESCO electricity", "EUR"),
            bank_row("3", "0", "nothing"),
        ]
        return httpx.Response(200, json={"transactions": rows})

    monkeypatch.setattr(
        "app.connectors.open_bank.get_settings", lambda: Settings(OBP_BASE_URL="https://bank.test/")
    )
    monkeypatch.setattr("app.connectors.open_bank.httpx.get", fake)
    body = {"user_id": uid, **BODY}
    assert client.post("/connect/open-bank", json=body).status_code == 403
    assert not seen
    grant_consent(db, uid, "bank")
    r = client.post("/connect/open-bank", json=body)
    assert r.status_code == 200, r.text
    got = [(t["direction"], t["type"], t["amount_bdt"]) for t in r.json()["transactions"]]
    assert got == [("in", "income", 2000), ("out", "bill", to_bdt(10, "EUR"))]
    assert seen["url"] == "https://bank.test/obp/v5.1.0/my/banks/rbs/accounts/123/transactions"
    assert seen["headers"] == {"DirectLogin": "token=tok-secret"}
    assert "tok-secret" not in caplog.text
    assert "Secret Person" not in r.text
    confirm = {"user_id": uid, "transactions": r.json()["transactions"]}
    assert client.post("/upload/confirm", json=confirm).status_code == 200


def test_open_bank_lists_accounts(env, monkeypatch) -> None:
    client, db, uid = env
    grant_consent(db, uid, "bank")
    monkeypatch.setattr(
        "app.connectors.open_bank.get_settings", lambda: Settings(OBP_BASE_URL="https://bank.test")
    )
    seen = {}

    def fake(url, **kw):
        seen["url"] = url
        good = {"id": "123", "label": "Savings", "bank_id": "rbs", "views": []}
        return httpx.Response(200, json={"accounts": [good, {**good, "id": "../other"}]})

    monkeypatch.setattr("app.connectors.open_bank.httpx.get", fake)
    path = "/connect/open-bank/accounts"
    r = client.post(path, json={"user_id": uid, "access_token": " tok-secret "})
    assert r.json() == {"accounts": [{"bank_id": "rbs", "account_id": "123", "label": "Savings"}]}
    assert seen["url"] == "https://bank.test/obp/v5.1.0/my/accounts"
    bad = client.post(path, json={"user_id": uid, "access_token": "tok\nsecret"})
    assert bad.status_code == 422
    assert "secret" not in bad.text


def till_row(i: int, **extra) -> dict:
    return {
        "transactionId": f"yzlyrEsR{i:03d}", "trxDate": "2026-10-05T10:13:00Z", "msisdn": 722000000,
        "sender": "Secret Person", "transactiontype": "c2b-pay-bill-debit", "billreference": "3720",
        "amount": "168.00", "organizationname": "Shop", **extra,
    }  # fmt: skip


def test_mpesa_till_reads_every_page_without_customers(env, monkeypatch, caplog) -> None:
    client, db, uid = env
    body = {"user_id": uid, "short_code": "600000", "access_token": "tok-secret"}
    path = "/connect/mpesa-till"
    assert client.post(path, json=body).status_code == 403  # consent first
    grant_consent(db, uid, "bank")
    assert client.post(path, json=body).status_code == 503  # not configured
    settings = Settings(MPESA_BASE_URL="https://mpesa.test/")
    monkeypatch.setattr("app.connectors.mpesa_till.get_settings", lambda: settings)
    calls = []

    def fake(url, **kw):
        calls.append((url, kw["headers"], kw["json"]))
        first = int(kw["json"]["OffSetValue"])
        rows = [till_row(i) for i in range(first, min(first + 100, 130))]
        return httpx.Response(200, json={"ResponseCode": "1000", "Response": [rows]})

    monkeypatch.setattr("app.connectors.mpesa_till.httpx.post", fake)
    r = client.post(path, json=body)
    assert r.status_code == 200, r.text
    rows = r.json()["transactions"]
    assert len(rows) == 130
    assert rows[0]["amount_bdt"] == to_bdt(168, "KES")
    assert (rows[0]["direction"], rows[0]["txn_id"]) == ("in", "YZLYRESR000")
    assert [c[2]["OffSetValue"] for c in calls] == ["0", "100"]
    assert calls[0][0] == "https://mpesa.test/pulltransactions/v1/query"
    assert calls[0][1] == {"Authorization": "Bearer tok-secret"}
    assert "Secret Person" not in r.text and "722000000" not in r.text
    assert "tok-secret" not in caplog.text
    assert business_health([Transaction(**t) for t in rows], None).digital_sales_count == 130
    assert client.post(path, json={**body, "short_code": "1/../2"}).status_code == 422


@pytest.mark.parametrize(
    ("status", "reply", "expected"),
    [
        (200, {"ResponseCode": "1001", "Response": "[[]]"}, 200),
        (200, {"ResponseCode": "1000", "Response": [[{"amount": "x"}]]}, 503),
        (200, {}, 503),
        (401, {}, 403),
        (500, {}, 503),
    ],
)
def test_mpesa_till_replies(env, monkeypatch, status: int, reply: dict, expected: int) -> None:
    client, db, uid = env
    grant_consent(db, uid, "bank")
    settings = Settings(MPESA_BASE_URL="https://mpesa.test")
    monkeypatch.setattr("app.connectors.mpesa_till.get_settings", lambda: settings)
    monkeypatch.setattr(
        "app.connectors.mpesa_till.httpx.post", lambda *a, **k: httpx.Response(status, json=reply)
    )
    body = {"user_id": uid, "short_code": "600000", "access_token": "tok"}
    r = client.post("/connect/mpesa-till", json=body)
    assert r.status_code == expected
    assert expected != 200 or r.json() == {"transactions": []}


def test_sample_bank_is_for_demo_borrowers_only(env, monkeypatch) -> None:
    client, db, uid = env
    grant_consent(db, uid, "bank")
    path = "/connect/open-bank/sample"
    monkeypatch.setattr("app.portal_auth.demo_staff_enabled", lambda: True)
    assert client.post(path, json={"user_id": uid}).status_code == 404
    demo = demo_login_user(db, "newcomer")
    assert client.post(path, json={"user_id": demo}).status_code == 403  # consent first
    grant_consent(db, demo, "bank")
    r = client.post(path, json={"user_id": demo})
    kinds = {t["type"] for t in r.json()["transactions"]}
    assert kinds == {"income", "bill", "recharge", "savings", "transfer"}
    sales = client.post("/connect/mpesa-till/sample", json={"user_id": demo}).json()
    assert len(sales["transactions"]) == 12
    till = client.post("/connect/mpesa-till/sample", json={"user_id": uid})
    assert till.status_code == 404
    monkeypatch.setattr("app.portal_auth.demo_staff_enabled", lambda: False)
    assert client.post(path, json={"user_id": demo}).status_code == 404


@pytest.mark.parametrize(("status", "expected"), [(401, 403), (404, 403), (500, 503), (200, 503)])
def test_open_bank_failures(env, monkeypatch, status: int, expected: int) -> None:
    client, db, uid = env
    grant_consent(db, uid, "bank")
    body = {"user_id": uid, **BODY}
    assert client.post("/connect/open-bank", json=body).status_code == 503  # not configured
    monkeypatch.setattr(
        "app.connectors.open_bank.get_settings", lambda: Settings(OBP_BASE_URL="https://bank.test")
    )
    monkeypatch.setattr(
        "app.connectors.open_bank.httpx.get", lambda *a, **k: httpx.Response(status, json={})
    )
    assert client.post("/connect/open-bank", json=body).status_code == expected
    for bad in ("../../users", "a/b", ""):
        assert (
            client.post("/connect/open-bank", json={**body, "account_id": bad}).status_code == 422
        )


# ---- schedule ----------------------------------------------------------------------------


def test_schedule_is_monthly_unless_a_harvest_is_near() -> None:
    start = date(2026, 12, 25)
    plan, seasonal = build_schedule(10000, start)
    assert [p["due_date"] for p in plan] == ["2027-01-24", "2027-02-23", "2027-03-25"]
    assert not seasonal
    assert sum(p["amount_bdt"] for p in plan) == pytest.approx(10000)
    plan, seasonal = build_schedule(10000, start, "2027-05")
    assert [p["due_date"] for p in plan] == ["2027-06-01", "2027-07-01", "2027-08-01"]
    assert seasonal
    assert build_schedule(10000, start, "2027-12")[1] is False  # too long to wait
    assert build_schedule(10000, start, "2026-12")[1] is False  # cash is already in


def test_loan_waits_for_the_harvest_the_decision_used(env) -> None:
    client, db, uid = env
    app = Application(
        user_id=uid, amount_bdt=9000, status="approved", created_at=datetime(2026, 12, 25, tzinfo=UTC)
    )  # fmt: skip
    db.add(app)
    db.flush()
    decision = DecisionRecord(
        application_id=app.id, user_id=uid, score=700, band="Good", p_repay=0.9, approved=True,
        group="F_rural", threshold_used=0.68, fairness_ok=True, model_version="t", reasons=[], tips=[],
    )  # fmt: skip
    db.add(decision)
    db.flush()
    details = {"insights": {"farm": {"repay_after": "2027-05"}}}
    db.add(AuditLog(user_id=uid, event="agent_decision", entity_type="decision",
                    entity_id=decision.id, details=details))  # fmt: skip
    db.commit()
    loan = client.get(f"/loans/{app.id}").json()
    assert loan["after_harvest"] is True
    assert loan["schedule"][0]["due_date"] == "2027-06-01"


# ---- reach and cut-off policy ----------------------------------------------------------------


def test_reach_counts_people_without_accounts_once(env) -> None:
    client, db, uid = env
    banked = User(
        phone_hash="b", gender="M", region="urban", division="Khulna", has_bank_account=True
    )
    db.add(banked)
    db.flush()
    for user_id in (uid, uid, banked.id):
        db.add(DecisionRecord(
            user_id=user_id, score=700, band="Good", p_repay=0.9, approved=True, group="F_rural",
            threshold_used=0.68, fairness_ok=True, model_version="t", reasons=[], tips=[],
        ))  # fmt: skip
    db.commit()
    r = reach_by_division(db)
    khulna = next(d for d in r["divisions"] if d["division"] == "Khulna")
    assert khulna["approved_without_account"] == 1
    assert len(r["divisions"]) == 8
    assert 60e6 < r["adults_without_account"] < 80e6
    assert client.get("/stats/reach").status_code == 200


def test_single_cutoff_ignores_group(monkeypatch) -> None:
    assert get_group_threshold("F_rural") != get_group_threshold("M_urban")
    monkeypatch.setattr("app.core.fairness.get_settings", lambda: Settings(SINGLE_CUTOFF=True))
    assert get_group_threshold("F_rural") == get_group_threshold("M_urban")


# ---- khata tables ----------------------------------------------------------------------------


def test_ruled_khata_is_read_with_the_right_columns() -> None:
    pytest.importorskip("tesserocr")
    lines = read_page((KHATA / "printed_0.jpg").read_bytes())
    assert [(e["amount_bdt"], e["direction"]) for e in lines] == [
        (850, "out"), (1200, "out"), (500, "in"), (640, "out"), (1200, "in"),
    ]  # fmt: skip
    assert lines[0]["date"] == "2026-10-03"


def test_total_row_is_not_an_entry() -> None:
    pytest.importorskip("tesserocr")
    lines = read_page((KHATA.parents[1] / "ocr/images/khata_01_grocery.jpg").read_bytes())
    assert [e["amount_bdt"] for e in lines] == [2400, 1000]


@pytest.mark.parametrize(
    ("text", "amount"),
    [("3400.00", 3400), ("1.200", 1200), ("500/", 500), ("12.50", 12.5), ("", 0), ("/", 0)],
)
def test_amount_punctuation(text: str, amount: float) -> None:
    assert to_amount(text) == amount


def test_other_photos_fall_back_to_the_vision_model() -> None:
    bills = KHATA.parents[1] / "ocr" / "images"
    assert read_page((bills / "bill_01_desco.jpg").read_bytes()) is None
    assert read_page(b"not an image") is None


def test_bkash_statement_upload(env) -> None:  # type: ignore[no-untyped-def]
    client, db, uid = env
    root = Path(__file__).resolve().parents[2]
    sample = (root / "apps/borrower/public/demo/bkash_statement.pdf").read_bytes()
    path, files = "/upload/statement", {"file": ("s.pdf", sample, "application/pdf")}
    form = {"user_id": uid, "password": "01000000000"}
    assert client.post(path, data=form, files=files).status_code == 403  # consent first
    grant_consent(db, uid, "sms")
    assert client.post(path, data={**form, "password": "x"}, files=files).status_code == 423
    bad = {"file": ("s.pdf", b"nope", "application/pdf")}
    assert client.post(path, data=form, files=bad).status_code == 422
    reply = client.post(path, data=form, files=files).json()
    assert len(reply["transactions"]) == 66 and reply["months_covered"] > 5
    old = client.post("/upload/bkash-statement", data=form, files=files)  # app 1.2 still works
    assert old.json() == reply

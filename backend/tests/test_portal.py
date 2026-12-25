"""Portal integration tests using SQLite and the local scoring pipeline, without an LLM mock."""

import base64
import json
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from app.api.routers import sign_in
from app.config import get_settings
from app.core.model import get_model_version
from app.db.models import Application, AuditLog, DecisionRecord, PortalAccount, User
from app.db.session import create_app_engine, get_db, get_session_factory, init_db
from app.llm.client import reset_llm_client
from app.main import create_app
from app.portal_auth import password_hash
from app.security import issue_token
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

PASSWORD = "integration-only-passphrase"
SENT: list[tuple[str, str]] = []


@pytest.fixture
def portal_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("LLM_MODE", "local")
    monkeypatch.setenv("API_KEYS", "")
    SENT.clear()
    monkeypatch.setattr(sign_in, "send_mail", lambda to, _subject, body: SENT.append((to, body)))
    get_settings.cache_clear()
    reset_llm_client()
    engine = create_app_engine(f"sqlite:///{tmp_path / 'portal.db'}")
    init_db(engine)
    factory = get_session_factory(engine)
    with factory() as db:
        db.add(
            PortalAccount(username="operator", role="admin", password_hash=password_hash(PASSWORD))
        )
        db.commit()

    def session() -> Generator[Any, None, None]:
        with factory() as db:
            yield db

    app = create_app()
    app.dependency_overrides[get_db] = session
    try:
        with TestClient(app) as client:
            yield client
    finally:
        engine.dispose()
        get_settings.cache_clear()
        reset_llm_client()


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class Phone:
    """The app on one phone: a key that only signs after a fingerprint or face match."""

    def __init__(self) -> None:
        self.key = ec.generate_private_key(ec.SECP256R1())

    def proof(self, challenge: str) -> dict[str, str]:
        der = self.key.public_key().public_bytes(
            serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        signature = self.key.sign(challenge.encode(), ec.ECDSA(hashes.SHA256()))
        return {
            "public_key": base64.b64encode(der).decode(),
            "signature": base64.b64encode(signature).decode(),
        }


def sign_up_values(username: str) -> dict[str, str]:
    return {
        "username": username,
        "password": PASSWORD,
        "email": f"{username}@example.com",
        "gender": "F",
        "region": "urban",
        "division": "Dhaka",
        "lang": "en",
    }


def code_for(email: str) -> str:
    return next(body for to, body in reversed(SENT) if to == email).split("code is ")[1][:6]


def finish(client: TestClient, step: dict[str, Any], email: str, phone: Phone) -> Any:
    ticket = {"ticket": step["ticket"]}
    checked = client.post("/portal/borrower/code", json={**ticket, "code": code_for(email)}).json()
    return client.post(
        "/portal/borrower/biometric", json={**ticket, "app": phone.proof(checked["challenge"])}
    )


def register(client: TestClient, username: str, phone: Phone | None = None) -> dict[str, Any]:
    values = sign_up_values(username)
    step = client.post("/portal/borrower/sign-up", json=values)
    assert step.status_code == 200, step.text
    result = finish(client, step.json(), values["email"], phone or Phone())
    assert result.status_code == 200, result.text
    return result.json()


def test_draft_is_private_and_becomes_a_real_scored_application(portal_client: TestClient) -> None:
    owner = register(portal_client, "borrower")
    other = register(portal_client, "other")
    headers = bearer(owner["token"])
    other_headers = bearer(other["token"])
    amount = {"amount_bdt": 9000}

    draft = portal_client.post("/portal/borrower/applications", headers=headers, json=amount)
    assert draft.status_code == 201
    application_id = draft.json()["id"]
    path = f"/portal/borrower/applications/{application_id}"
    assert portal_client.get("/portal/borrower/applications", headers=other_headers).json() == []
    assert portal_client.put(path, headers=other_headers, json=amount).status_code == 404
    assert portal_client.put(path, headers=headers, json={"amount_bdt": 9200}).status_code == 200

    assert (
        portal_client.post(
            "/consent",
            headers=headers,
            json={
                "user_id": owner["user_id"],
                "source": "sms",
            },
        ).status_code
        == 201
    )
    fixture = Path(__file__).resolve().parents[2] / "apps/borrower/public/demo/moon_sms.json"
    sample = json.loads(fixture.read_text())
    parse = portal_client.post(
        "/upload/sms",
        headers=headers,
        json={
            "user_id": owner["user_id"],
            "raw_text": "\n".join(sample["sms"]),
        },
    )
    assert parse.status_code == 200
    assert parse.json()["transactions"]
    confirm = portal_client.post(
        "/upload/confirm",
        headers=headers,
        json={
            "user_id": owner["user_id"],
            "transactions": parse.json()["transactions"],
            "requested_amount_bdt": 9200,
        },
    )
    assert confirm.status_code == 200
    assert confirm.json()["can_apply"]
    payload = {"user_id": owner["user_id"], "application_id": application_id}
    scored = portal_client.post("/apply", headers=headers, json=payload)
    assert scored.status_code == 200
    decision = scored.json()["decision"]
    assert decision["application_id"] == application_id
    assert decision["model_version"] == get_model_version()
    history = portal_client.get("/portal/borrower/applications", headers=headers).json()
    assert [(row["id"], row["amount_bdt"]) for row in history] == [(application_id, 9200)]
    assert portal_client.post("/apply", headers=headers, json=payload).status_code == 409
    assert portal_client.delete(path, headers=headers).status_code == 404
    assert (
        portal_client.get(f"/explain/{decision['decision_id']}", headers=other_headers).status_code
        == 403
    )
    assert (
        portal_client.post(f"/loans/{application_id}/disburse", headers=headers).status_code == 409
    )


def test_staff_crud_permissions_and_session_revocation(portal_client: TestClient) -> None:
    def login(username: str) -> dict[str, str]:
        reply = portal_client.post(
            "/portal/staff/login", json={"username": username, "password": PASSWORD}
        )
        assert reply.status_code == 200
        return bearer(reply.json()["token"])

    admin = login("operator")
    created = portal_client.post(
        "/portal/staff/accounts",
        headers=admin,
        json={
            "username": "portfolio",
            "role": "analyst",
            "password": PASSWORD,
        },
    )
    assert created.status_code == 201
    account_id = created.json()["id"]
    analyst = login("portfolio")
    assert portal_client.get("/stats/overview", headers=analyst).status_code == 200
    assert portal_client.get("/decisions", headers=analyst).status_code == 403
    assert portal_client.get("/portal/staff/accounts", headers=analyst).status_code == 403
    assert portal_client.get("/portal/staff/applications", headers=analyst).status_code == 403

    account_url = f"/portal/staff/accounts/{account_id}"
    updated = portal_client.put(
        account_url, headers=admin, json={"role": "reviewer", "active": True}
    )
    assert updated.status_code == 200
    assert portal_client.get("/portal/staff/me", headers=analyst).status_code == 401
    reviewer = login("portfolio")
    assert portal_client.get("/portal/staff/applications", headers=reviewer).status_code == 200
    assert portal_client.get("/stats/overview", headers=reviewer).status_code == 403
    assert portal_client.delete(account_url, headers=admin).status_code == 204
    assert portal_client.get("/portal/staff/me", headers=reviewer).status_code == 401

    audit = portal_client.get("/portal/staff/audit", headers=admin)
    assert [event["event"] for event in audit.json()] == [
        "staff_deleted",
        "staff_updated",
        "staff_created",
    ]


def test_demo_logins_are_opt_in(portal_client: TestClient) -> None:
    assert portal_client.get("/portal/config").json()["demo_logins"] is False
    response = portal_client.post("/portal/borrower/demo-login", json={"persona": "moon"})
    assert response.status_code == 404
    assert portal_client.post("/portal/staff/demo-login").status_code == 404


def test_demo_officer_sees_only_sample_borrowers(
    portal_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = next(portal_client.app.dependency_overrides[get_db]())  # type: ignore[attr-defined]
    real = User(phone_hash="r" * 64, gender="F", region="rural", division="Sylhet")
    db.add(real)
    db.flush()
    hidden = Application(user_id=real.id, status="needs_review", amount_bdt=7777)
    db.add(hidden)
    db.commit()
    secret = f"/portal/staff/applications/{hidden.id}"

    monkeypatch.setenv("DEMO_LOGINS", "true")
    get_settings.cache_clear()
    assert portal_client.get("/portal/config").json()["demo_staff"] is True
    first = portal_client.post("/portal/staff/demo-login").json()
    officer = bearer(portal_client.post("/portal/staff/demo-login").json()["token"])
    assert first["account"]["permissions"] == ["applications:read", "applications:review"]

    rows = portal_client.get("/portal/staff/applications", headers=officer).json()
    assert len(rows) == 4 and 7777 not in [row["amount_bdt"] for row in rows]
    for method, path in (
        ("GET", f"{secret}/evidence"),
        ("GET", f"{secret}/reviews"),
        ("POST", f"{secret}/reviews"),
        ("POST", f"/portal/staff/ai/applications/{hidden.id}/brief"),
    ):
        body = {"outcome": "closed", "note": "x"} if path.endswith("reviews") else None
        assert portal_client.request(method, path, json=body, headers=officer).status_code == 404
    for path in ("/decisions", "/stats/overview", "/portal/staff/audit", "/portal/staff/accounts"):
        assert portal_client.get(path, headers=officer).status_code == 403

    waiting = "/portal/staff/applications?status=needs_review"
    [shop] = portal_client.get(waiting, headers=officer).json()
    case = f"/portal/staff/applications/{shop['id']}"
    evidence = portal_client.get(f"{case}/evidence", headers=officer).json()
    assert evidence["self_declared_income"] and evidence["business"]["customers"] == 4
    note = {"outcome": "in_review", "note": "Asked for the khata book"}
    assert portal_client.post(f"{case}/reviews", json=note, headers=officer).status_code == 201

    # A real administrator is not limited, cannot repurpose the demo account, and can end it
    login = {"username": "operator", "password": PASSWORD}
    admin = bearer(portal_client.post("/portal/staff/login", json=login).json()["token"])
    assert portal_client.get(f"{secret}/reviews", headers=admin).status_code == 200
    accounts = portal_client.get("/portal/staff/accounts", headers=admin).json()
    assert [a["username"] for a in accounts] == ["operator"]
    change = {"role": "reviewer", "active": True}
    path = f"/portal/staff/accounts/{first['account']['id']}"
    assert portal_client.put(path, json=change, headers=admin).status_code == 404

    monkeypatch.setenv("DEMO_LOGINS", "false")
    get_settings.cache_clear()
    assert portal_client.get("/portal/staff/me", headers=officer).status_code == 401


@pytest.mark.parametrize("persona", ["moon", "student", "homemaker", "newcomer"])
def test_demo_login_opens_one_reusable_borrower(
    portal_client: TestClient, monkeypatch: pytest.MonkeyPatch, persona: str
) -> None:
    monkeypatch.setenv("DEMO_LOGINS", "true")
    get_settings.cache_clear()
    assert portal_client.get("/portal/config").json()["demo_logins"] is True
    path = "/portal/borrower/demo-login"
    first = portal_client.post(path, json={"persona": persona})
    second = portal_client.post(path, json={"persona": persona})
    assert first.status_code == second.status_code == 200
    assert first.json()["user_id"] == second.json()["user_id"]
    headers = bearer(first.json()["token"])
    applications = portal_client.get("/portal/borrower/applications", headers=headers).json()
    assert len(applications) == (0 if persona == "newcomer" else 1)
    assert portal_client.get("/portal/staff/me", headers=headers).status_code == 401
    # sample cases exist before the officer signs in, so a new application is the newest one
    db = next(portal_client.app.dependency_overrides[get_db]())  # type: ignore[attr-defined]
    before = db.query(Application).count()
    portal_client.post("/portal/staff/demo-login")
    assert db.query(Application).count() == before == 4


def test_demo_login_clears_only_old_abandoned_drafts(
    portal_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEMO_LOGINS", "true")
    get_settings.cache_clear()
    path, body = "/portal/borrower/demo-login", {"persona": "moon"}
    user_id = portal_client.post(path, json=body).json()["user_id"]
    db = next(portal_client.app.dependency_overrides[get_db]())  # type: ignore[attr-defined]
    other = User(phone_hash="o" * 64, gender="F", region="rural", division="Sylhet")
    db.add(other)
    db.flush()
    old = datetime.now(UTC) - timedelta(hours=3)
    db.add_all(
        [
            Application(user_id=user_id, status="draft", amount_bdt=1, created_at=old),
            Application(user_id=user_id, status="draft", amount_bdt=2),
            Application(user_id=user_id, status="needs_review", amount_bdt=3, created_at=old),
            Application(user_id=other.id, status="draft", amount_bdt=4, created_at=old),
        ]
    )
    db.commit()
    portal_client.post(path, json=body)
    left = {a.amount_bdt for a in db.query(Application).filter(Application.amount_bdt < 5)}
    assert left == {2, 3, 4}


def test_sample_borrower_can_finish_a_loan_but_a_real_one_cannot(
    portal_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEMO_LOGINS", "true")
    get_settings.cache_clear()
    db = next(portal_client.app.dependency_overrides[get_db]())  # type: ignore[attr-defined]
    session = portal_client.post("/portal/borrower/demo-login", json={"persona": "moon"}).json()
    sample = Application(user_id=session["user_id"], status="approved", amount_bdt=3000)
    real = User(phone_hash="q" * 64, gender="F", region="rural", division="Sylhet")
    db.add_all([sample, real])
    db.flush()
    owned = Application(user_id=real.id, status="approved", amount_bdt=3000)
    db.add(owned)
    db.commit()

    headers = bearer(session["token"])
    offer = portal_client.get(f"/loans/{sample.id}", headers=headers).json()
    assert offer["terms"] == {"annual_rate_pct": 0, "fees_bdt": 0, "total_bdt": 3000}
    accept = {"accepted_terms": True}
    reply = portal_client.post(f"/loans/{sample.id}/disburse", json=accept, headers=headers)
    assert reply.status_code == 200
    entry = db.query(AuditLog).filter_by(event="loan_disbursed", entity_id=sample.id).one()
    assert entry.details["accepted_terms"] is True
    for n in range(3):
        body = {"amount_bdt": 1000, "on_time": True, "idempotency_key": f"k{n}"}
        reply = portal_client.post(f"/loans/{sample.id}/repayments", json=body, headers=headers)
        assert reply.status_code == 200
    upgrade = portal_client.post(f"/loans/{sample.id}/limit-upgrade", json={}, headers=headers)
    assert upgrade.json()["credit_limit_bdt"] == 3600

    theirs = bearer(issue_token(real.id)[0])
    assert portal_client.get(f"/loans/{owned.id}", headers=theirs).json()["terms"] is None
    assert portal_client.post(f"/loans/{owned.id}/disburse", headers=theirs).status_code == 409
    body = {"amount_bdt": 1000, "on_time": True}
    reply = portal_client.post(f"/loans/{owned.id}/repayments", json=body, headers=theirs)
    assert reply.status_code == 403

    monkeypatch.setenv("DEMO_LOGINS", "false")
    get_settings.cache_clear()
    assert portal_client.post(f"/loans/{sample.id}/disburse", headers=headers).status_code == 409


def test_android_app_download(
    portal_client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    apk = tmp_path / "app.apk"
    monkeypatch.setenv("ANDROID_APK", str(apk))
    get_settings.cache_clear()
    assert portal_client.get("/portal/config").json()["android_app_mb"] is None
    assert portal_client.get("/download/trustledger.apk").status_code == 404
    apk.write_bytes(b"x" * 2_000_000)
    assert portal_client.get("/portal/config").json()["android_app_mb"] == 2.0
    reply = portal_client.get("/download/trustledger.apk")
    assert reply.headers["content-type"] == "application/vnd.android.package-archive"
    assert "TrustLedger.apk" in reply.headers["content-disposition"]
    # nothing on the way may compress it: Android needs the exact size and bytes
    assert "no-transform" in reply.headers["cache-control"]
    assert reply.headers["content-encoding"] == "identity"
    assert reply.headers["content-length"] == "2000000"


def test_account_route_scores_messages_like_the_demo_route(
    portal_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bills paid on the 12th are on time unless a bill photo shows an earlier due date."""
    monkeypatch.setenv("DEMO_LOGINS", "true")
    get_settings.cache_clear()
    session = portal_client.post("/portal/borrower/demo-login", json={"persona": "newcomer"}).json()
    headers, user_id = bearer(session["token"]), session["user_id"]
    portal_client.post("/consent", json={"user_id": user_id, "source": "sms"}, headers=headers)
    sample = Path(__file__).parents[2] / "apps/borrower/public/demo/moon_sms.json"
    messages = json.loads(sample.read_text(encoding="utf-8"))["sms"]
    parsed = portal_client.post(
        "/upload/sms",
        json={"user_id": user_id, "raw_text": "\n".join(messages)},
        headers=headers,
    ).json()
    body = {"user_id": user_id, "transactions": parsed["transactions"]}
    saved = portal_client.post("/upload/confirm", json=body, headers=headers).json()
    assert saved["features"]["bills_on_time"] > 0.95
    result = portal_client.post(
        "/apply", json={"user_id": user_id, "amount_bdt": 15000}, headers=headers
    ).json()
    assert result["status"] == "approved"


def test_borrower_can_ask_a_person_to_check_a_decline(portal_client: TestClient) -> None:
    db = next(portal_client.app.dependency_overrides[get_db]())  # type: ignore[attr-defined]
    owner = register(portal_client, "declined-borrower")
    other = register(portal_client, "someone-else")
    declined = Application(user_id=owner["user_id"], status="rejected", amount_bdt=9000)
    approved = Application(user_id=owner["user_id"], status="approved", amount_bdt=9000)
    db.add_all([declined, approved])
    db.flush()
    db.add(
        DecisionRecord(
            application_id=declined.id, user_id=owner["user_id"], p_repay=0.4, score=480,
            band="Building", approved=False, reasons=[], tips=[], group="F_urban",
            threshold_used=0.7, model_version="test",
        )
    )  # fmt: skip
    db.commit()

    def ask(app_id: str, who: dict[str, Any]) -> Any:
        path = f"/portal/borrower/applications/{app_id}/review-request"
        return portal_client.post(path, headers=bearer(who["token"]))

    assert ask(declined.id, other).status_code == 404
    assert ask(approved.id, owner).status_code == 409
    for _ in range(2):  # asking again changes nothing
        assert ask(declined.id, owner).json() == {"status": "needs_review"}
    assert db.query(AuditLog).filter_by(event="review_requested").count() == 1

    login = {"username": "operator", "password": PASSWORD}
    staff = bearer(portal_client.post("/portal/staff/login", json=login).json()["token"])
    waiting = portal_client.get("/portal/staff/applications?status=needs_review", headers=staff)
    assert [row["id"] for row in waiting.json()] == [declined.id]
    evidence = portal_client.get(
        f"/portal/staff/applications/{declined.id}/evidence", headers=staff
    )
    assert evidence.json()["borrower_asked"] is True


def test_borrower_gets_a_copy_of_only_their_own_data(portal_client: TestClient) -> None:
    owner = register(portal_client, "export-owner")
    other = register(portal_client, "export-other")
    for who, source in ((owner, "sms"), (other, "farm")):
        body = {"user_id": who["user_id"], "source": source}
        assert (
            portal_client.post("/consent", json=body, headers=bearer(who["token"])).status_code
            == 201
        )
    data = portal_client.get("/me/export", headers=bearer(owner["token"])).json()
    assert data["profile"]["gender"] == "F"
    assert [c["source"] for c in data["consents"]] == ["sms"]
    assert other["user_id"] not in json.dumps(data)
    assert "phone_hash" not in json.dumps(data) and "password" not in json.dumps(data)
    assert portal_client.get("/me/export").status_code == 401


def test_privacy_notice_flags_follow_the_configuration(
    portal_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = portal_client.get("/portal/config").json()
    assert (config["external_ai"], config["hosted_abroad"]) == (False, False)
    monkeypatch.setenv("HOSTED_ABROAD", "true")
    get_settings.cache_clear()
    assert portal_client.get("/portal/config").json()["hosted_abroad"] is True

"""Password, then a code by email, then a fingerprint or face check. No step can be skipped."""

import hashlib
import json
import time
from typing import Any

import cbor2
import pytest
from app.api.routers import sign_in
from app.db.models import DeviceKey, PortalAccount, SignInStep, User
from app.db.session import get_db
from app.mailer import MailError
from app.portal_auth import password_hash
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url

from backend.tests.test_portal import (
    PASSWORD,
    SENT,
    Phone,
    bearer,
    code_for,
    finish,
    portal_client,  # noqa: F401
    register,
    sign_up_values,
)

ORIGIN = "http://testserver"


def post(client: TestClient, path: str, body: dict[str, Any], **kw: Any) -> Any:
    return client.post(f"/portal/borrower/{path}", json=body, **kw)


def database(client: TestClient) -> Any:
    return next(client.app.dependency_overrides[get_db]())  # type: ignore[attr-defined]


class Browser:
    """A browser with a fingerprint reader (WebAuthn, no attestation)."""

    def __init__(self, verified: bool = True) -> None:
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.id = b"credential-0001!"
        self.flags = 0x01 | (0x04 if verified else 0)
        self.count = 0

    def _client(self, kind: str, challenge: str, origin: str) -> bytes:
        return json.dumps({"type": kind, "challenge": challenge, "origin": origin}).encode()

    def _data(self, rp: str, extra: bytes = b"", flags: int = 0) -> bytes:
        self.count += 1
        head = hashlib.sha256(rp.encode()).digest() + bytes([self.flags | flags])
        return head + self.count.to_bytes(4, "big") + extra

    def _wrap(self, response: dict[str, Any]) -> dict[str, Any]:
        name = bytes_to_base64url(self.id)
        return {"id": name, "rawId": name, "type": "public-key", "response": response}

    def create(self, options: dict[str, Any], origin: str = ORIGIN) -> dict[str, Any]:
        n = self.key.public_key().public_numbers()
        cose = {1: 2, 3: -7, -1: 1, -2: n.x.to_bytes(32, "big"), -3: n.y.to_bytes(32, "big")}
        extra = bytes(16) + len(self.id).to_bytes(2, "big") + self.id + cbor2.dumps(cose)
        data = self._data(options["rp"]["id"], extra, 0x40)
        attestation = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": data})
        client_data = self._client("webauthn.create", options["challenge"], origin)
        return self._wrap(
            {
                "clientDataJSON": bytes_to_base64url(client_data),
                "attestationObject": bytes_to_base64url(attestation),
                "transports": ["internal"],
            }
        )

    def get(self, options: dict[str, Any], origin: str = ORIGIN) -> dict[str, Any]:
        client_data = self._client("webauthn.get", options["challenge"], origin)
        data = self._data(options["rpId"])
        signed = data + hashlib.sha256(client_data).digest()
        return self._wrap(
            {
                "clientDataJSON": bytes_to_base64url(client_data),
                "authenticatorData": bytes_to_base64url(data),
                "signature": bytes_to_base64url(self.key.sign(signed, ec.ECDSA(hashes.SHA256()))),
            }
        )


def web_code(client: TestClient, step: dict[str, Any], email: str) -> dict[str, Any]:
    body = {"ticket": step["ticket"], "code": code_for(email)}
    reply = post(client, "code", body, headers={"Origin": ORIGIN})
    assert reply.status_code == 200, reply.text
    return reply.json()


def test_no_account_exists_until_every_step_is_done(portal_client: TestClient) -> None:  # noqa: F811
    db = database(portal_client)
    values = sign_up_values("rahima")
    step = post(portal_client, "sign-up", values).json()
    assert step["email"] == "r•••@example.com" and "token" not in step
    ticket = {"ticket": step["ticket"]}

    # Skipping ahead, or guessing, gets nowhere
    early = {**ticket, "app": Phone().proof("anything")}
    assert post(portal_client, "biometric", early).status_code == 410
    right = code_for(values["email"])
    wrong = f"{(int(right) + 1) % 10**6:06d}"
    assert post(portal_client, "code", {**ticket, "code": wrong}).json()["detail"] == "wrong_code"
    checked = post(portal_client, "code", {**ticket, "code": right}).json()
    assert checked["step"] == "biometric" and "token" not in checked
    assert post(portal_client, "biometric", ticket).status_code == 400
    old_challenge = {**ticket, "app": Phone().proof("another challenge")}
    assert post(portal_client, "biometric", old_challenge).status_code == 400
    assert db.query(User).count() == 0

    good = {**ticket, "app": Phone().proof(checked["challenge"])}
    session = post(portal_client, "biometric", good).json()
    assert portal_client.get("/portal/borrower/profile", headers=bearer(session["token"])).json()
    assert post(portal_client, "biometric", good).status_code == 410  # used once
    assert db.query(SignInStep).count() == 0
    account = db.query(PortalAccount).filter_by(username="rahima").one()
    assert account.email == values["email"]


def test_five_wrong_codes_end_the_sign_in(portal_client: TestClient) -> None:  # noqa: F811
    values = sign_up_values("guesser")
    ticket = {"ticket": post(portal_client, "sign-up", values).json()["ticket"]}
    right = code_for(values["email"])
    wrong = {**ticket, "code": f"{(int(right) + 1) % 10**6:06d}"}
    assert [post(portal_client, "code", wrong).status_code for _ in range(6)] == [400] * 5 + [410]
    assert post(portal_client, "code", {**ticket, "code": right}).status_code == 410


def test_codes_expire_and_can_be_sent_again(
    portal_client: TestClient,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    values = sign_up_values("slow")
    ticket = {"ticket": post(portal_client, "sign-up", values).json()["ticket"]}
    first = code_for(values["email"])
    assert post(portal_client, "code/resend", ticket).status_code == 429  # too soon
    now = time.time()
    monkeypatch.setattr(sign_in.time, "time", lambda: now + 60)
    assert post(portal_client, "code/resend", ticket).status_code == 200
    assert len(SENT) == 2
    second = code_for(values["email"])
    if first != second:
        assert post(portal_client, "code", {**ticket, "code": first}).status_code == 400
    monkeypatch.setattr(sign_in.time, "time", lambda: now + 700)
    assert post(portal_client, "code", {**ticket, "code": second}).status_code == 410


def test_signing_in_again_on_the_same_and_a_new_phone(portal_client: TestClient) -> None:  # noqa: F811
    db = database(portal_client)
    phone = Phone()
    owner = register(portal_client, "karim", phone)
    login = {"username": "karim", "password": PASSWORD, "lang": "en"}
    for device, keys in ((phone, 1), (Phone(), 2)):
        step = post(portal_client, "sign-in", login).json()
        again = finish(portal_client, step, "karim@example.com", device)
        assert again.json()["user_id"] == owner["user_id"]
        assert db.query(DeviceKey).count() == keys
    assert post(portal_client, "sign-in", {**login, "password": "nope"}).status_code == 401

    data = portal_client.get("/me/export", headers=bearer(owner["token"])).json()
    assert data["account"]["email"] == "karim@example.com"
    assert "password" not in json.dumps(data) and "public_key" not in json.dumps(data)
    assert portal_client.delete("/me", headers=bearer(owner["token"])).status_code == 200
    db.expire_all()
    assert db.query(DeviceKey).count() == db.query(PortalAccount).filter_by(role="borrower").count()
    assert db.query(DeviceKey).count() == 0


def test_names_and_emails_are_used_once(portal_client: TestClient) -> None:  # noqa: F811
    register(portal_client, "first")
    same_name = {**sign_up_values("first"), "email": "new@example.com"}
    assert post(portal_client, "sign-up", same_name).json()["detail"] == "username_taken"
    same_email = {**sign_up_values("second"), "email": "FIRST@example.com"}
    assert post(portal_client, "sign-up", same_email).json()["detail"] == "email_taken"
    bad = {**sign_up_values("third"), "email": "a@example.com\nBcc: b@example.com"}
    assert post(portal_client, "sign-up", bad).status_code == 422


def test_an_older_account_adds_its_email_first(portal_client: TestClient) -> None:  # noqa: F811
    db = database(portal_client)
    user = User(phone_hash="o" * 64, gender="M", region="rural", division="Khulna")
    db.add(user)
    db.flush()
    db.add(
        PortalAccount(
            username="older",
            password_hash=password_hash(PASSWORD),
            role="borrower",
            user_id=user.id,
        )
    )
    db.commit()
    login = {"username": "older", "password": PASSWORD, "lang": "en"}
    assert post(portal_client, "sign-in", login).json() == {"step": "email"}
    step = post(portal_client, "sign-in", {**login, "email": "older@example.com"}).json()
    done = finish(portal_client, step, "older@example.com", Phone())
    assert done.json()["user_id"] == user.id
    # From now on codes go only there, whatever the request says
    SENT.clear()
    post(portal_client, "sign-in", {**login, "email": "thief@example.com"})
    assert [to for to, _ in SENT] == ["older@example.com"]


def test_older_apps_are_asked_to_update(portal_client: TestClient) -> None:  # noqa: F811
    for path in ("login", "register"):
        assert post(portal_client, path, {"username": "a", "password": "b"}).status_code == 426


def test_browser_sign_up_and_sign_in(portal_client: TestClient) -> None:  # noqa: F811
    browser, values = Browser(), sign_up_values("webuser")
    here = {"Origin": ORIGIN}
    step = post(portal_client, "sign-up", values).json()
    options = web_code(portal_client, step, values["email"])
    assert options["web_create"]["authenticatorSelection"]["userVerification"] == "required"
    assert "web_get" not in options

    def send(credential: dict[str, Any], ticket: str, headers: dict[str, str] = here) -> Any:
        body = {"ticket": ticket, "web": credential}
        return post(portal_client, "biometric", body, headers=headers)

    ticket = step["ticket"]
    unchecked = Browser(verified=False).create(options["web_create"])
    assert send(unchecked, ticket).status_code == 400  # present, but no fingerprint or face
    phished = browser.create(options["web_create"], "https://trustledger.example")
    assert send(phished, ticket).status_code == 400
    usb = browser.create(options["web_create"])
    usb["response"]["transports"] = ["usb"]
    assert send(usb, ticket).status_code == 400
    made = browser.create(options["web_create"])
    assert send(made, ticket, {"Origin": "https://evil.example"}).status_code == 400
    owner = send(made, ticket)
    assert owner.status_code == 200, owner.text

    login = {"username": "webuser", "password": PASSWORD, "lang": "en"}
    step = post(portal_client, "sign-in", login).json()
    options = web_code(portal_client, step, values["email"])
    stranger = Browser().get(options["web_get"])
    assert send(stranger, step["ticket"]).status_code == 400
    again = send(browser.get(options["web_get"]), step["ticket"])
    assert again.json()["user_id"] == owner.json()["user_id"]
    assert base64url_to_bytes(options["web_get"]["allowCredentials"][0]["id"]) == browser.id


def test_mail_problems_and_limits(
    portal_client: TestClient,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    register(portal_client, "busy")
    login = {"username": "busy", "password": PASSWORD, "lang": "bn"}
    codes = [post(portal_client, "sign-in", login).status_code for _ in range(7)]
    assert codes == [200] * 6 + [429]

    def broken(*_args: str) -> None:
        raise MailError("down")

    monkeypatch.setattr(sign_in, "send_mail", broken)
    assert post(portal_client, "sign-up", sign_up_values("nomail")).status_code == 503


def test_old_unfinished_sign_ups_are_deleted(portal_client: TestClient) -> None:  # noqa: F811
    db = database(portal_client)
    post(portal_client, "sign-up", sign_up_values("leaver"))
    db.query(SignInStep).update({"created_at": int(time.time()) - 4000})
    db.commit()
    sign_in.purge_old_steps(db)
    assert db.query(SignInStep).count() == 0

"""The e-loan cap, and repayments the borrower already has."""

import pytest
from app.core.debt import MAX_LOAN_BDT, debt_check
from fastapi.testclient import TestClient

from backend.tests.test_portal import bearer, portal_client, register  # noqa: F401


@pytest.mark.parametrize(
    ("existing", "ratio", "share", "heavy"),
    [
        (0, 1.0, 0.3333, False),  # 15,000 asked, 15,000 a month earned, 5,000 instalment
        (2000, 1.0, 0.4667, False),
        (4000, 1.0, 0.6, True),
        (4000, None, None, True),  # income unknown: a person decides
        (0, None, None, False),
        (0, 3.0, 1.0, False),  # no other loans: the score already weighs the amount
    ],
)
def test_debt_share(existing: int, ratio: float | None, share: float | None, heavy: bool) -> None:
    result = debt_check(15000, existing, ratio)
    assert result == {"existing_monthly_bdt": existing, "share": share, "heavy": heavy}


def test_not_asked_means_no_check() -> None:
    assert debt_check(15000, None, 1.0) is None


def test_draft_keeps_existing_loans_and_refuses_more_than_the_cap(
    portal_client: TestClient,  # noqa: F811
) -> None:
    headers = bearer(register(portal_client, "borrower")["token"])
    path = "/portal/borrower/applications"
    draft = {"amount_bdt": MAX_LOAN_BDT, "existing_monthly_bdt": 2500}
    made = portal_client.post(path, json=draft, headers=headers)
    assert made.status_code == 201
    assert portal_client.get(path, headers=headers).json()[0]["existing_monthly_bdt"] == 2500
    # An older app edits the amount without mentioning loans
    portal_client.put(f"{path}/{made.json()['id']}", json={"amount_bdt": 9000}, headers=headers)
    row = portal_client.get(path, headers=headers).json()[0]
    assert (row["amount_bdt"], row["existing_monthly_bdt"]) == (9000, 2500)
    too_much = {"amount_bdt": MAX_LOAN_BDT + 1}
    assert portal_client.post(path, json=too_much, headers=headers).status_code == 422

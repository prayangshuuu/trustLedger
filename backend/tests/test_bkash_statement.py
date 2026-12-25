"""bKash statement PDF: the made-up sample from backend/scripts/make_sample_statement.py."""

import io
from collections import Counter
from pathlib import Path

import pypdf
import pytest
from app.parsers import bkash_statement
from app.parsers.bkash_statement import (
    StatementError,
    StatementPasswordError,
    _Row,
    _transaction,
    parse_statement,
)
from app.parsers.features import extract_features

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = (ROOT / "apps/borrower/public/demo/bkash_statement.pdf").read_bytes()
PASSWORD = "01000000000"


def test_every_row_and_column_is_read() -> None:
    found = parse_statement(SAMPLE, PASSWORD)
    kinds = Counter((t.type, t.direction) for t in found)
    assert kinds == {
        ("income", "in"): 6,
        ("bill", "out"): 6,
        ("recharge", "out"): 12,
        ("savings", "out"): 6,
        ("transfer", "out"): 36,
    }
    assert {t.amount_bdt for t in found if t.type == "income"} == {15500}
    assert all(t.confidence > 0.9 and t.txn_id for t in found)
    assert found[0].date.isoformat().startswith("2026-06-02T10:")
    people = {t.counterparty for t in found if t.type == "transfer"}
    assert people == {"Receiver", "Cash out", "Payment: SAMPLE GROCERY SHOP"}
    assert not any("01000000" in t.model_dump_json() for t in found)  # no phone numbers


def test_statement_makes_a_full_set_of_features() -> None:
    result = extract_features(parse_statement(SAMPLE, PASSWORD), 15000)
    assert not result.needs_bhorsha
    assert result.features["monthly_inflow_bdt"] == 15500
    assert result.features["bills_on_time"] > 0.95
    assert result.features["sends_money_home"] == 1


def test_locked_wrong_and_foreign_files() -> None:
    for password in ("", "wrong"):
        with pytest.raises(StatementPasswordError):
            parse_statement(SAMPLE, password)
    blank = pypdf.PdfWriter()
    blank.add_blank_page(200, 200)
    out = io.BytesIO()
    blank.write(out)
    for data in (b"not a pdf", b"%PDF-1.7 broken", out.getvalue()):
        with pytest.raises(StatementError):
            parse_statement(data, PASSWORD)


def test_edited_amounts_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    real = bkash_statement._pages
    monkeypatch.setattr(
        bkash_statement,
        "_pages",
        lambda d, p: [page.replace("15,500.00", "95,500.00") for page in real(d, p)],
    )
    with pytest.raises(StatementError, match="do not add up"):
        parse_statement(SAMPLE, PASSWORD)


@pytest.mark.parametrize(
    ("text", "amounts", "expected"),
    [
        ("Loan Disbursement Sample Bank / TRX ID: ABC1234567", {"In": 5000}, None),
        ("Payment Reversal TRX ID: ABC1234567", {"In": 300}, None),
        ("Send Money 01000000101 / TRX ID: ABC1234567 / loan", {"Out": 300}, "transfer"),
        ("Payment Received 01000000101 / TRX ID: ABC1234567", {"In": 300}, "income"),
        ("Remittance Sample Bank including Govt. Incentive", {"In": 9000}, "remittance"),
        ("Something New / TRX ID: ABC1234567", {"Out": 10}, "other"),
    ],
)
def test_row_meanings(text: str, amounts: dict[str, float], expected: str | None) -> None:
    row = _Row("05-Jun-26", text)
    row.time, row.amounts = "09:00:00 PM", amounts
    found = _transaction(row, doubtful=False)
    assert (found.type if found else None) == expected

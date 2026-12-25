"""bKash statement PDF: the made-up sample from backend/scripts/make_sample_statement.py."""

import io
from collections import Counter
from pathlib import Path

import pypdf
import pytest
from app.parsers import wallet_statement
from app.parsers.features import extract_features
from app.parsers.wallet_statement import (
    StatementError,
    StatementPasswordError,
    _Row,
    _transaction,
    parse_statement,
)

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
    real = wallet_statement._pages
    monkeypatch.setattr(
        wallet_statement,
        "_pages",
        lambda d, p: [page.replace("15,500.00", "95,500.00") for page in real(d, p)],
    )
    with pytest.raises(StatementError, match="do not add up"):
        parse_statement(SAMPLE, PASSWORD)


# Made-up rows, printed the way different wallets lay out a table. Nagad does not publish its own
MOVES = [  # day, clock, type, party, taka in, taka out, fee
    (1, "10:05", "Cash In", "01000000200", 5000, 0, 0),
    (3, "14:20", "Merchant Payment", "SAMPLE SHOP", 0, 650, 0),
    (5, "09:00", "Money Received", "01000000201", 12500, 0, 0),
    (7, "21:15", "Mobile Recharge", "01000000202", 0, 199, 0),
    (9, "18:40", "Cash Out", "01000000203", 0, 3000, 37.5),
    (12, "11:30", "Bill Payment", "SAMPLE POWER", 0, 1200, 0),
    (15, "16:45", "P2P", "01000000204", 0, 1000, 5),
    (18, "08:10", "P2P", "01000000205", 700, 0, 0),
    (21, "13:00", "Loan Disbursement", "SAMPLE BANK", 4000, 0, 0),
]
EXPECTED = [
    (5000, "in", "income", "Cash In"),
    (650, "out", "transfer", "Payment: SAMPLE SHOP"),
    (12500, "in", "income", "Money Received"),
    (199, "out", "recharge", "Mobile Recharge"),
    (3000, "out", "transfer", "Cash out"),
    (1200, "out", "bill", "SAMPLE POWER"),
    (1000, "out", "transfer", "Receiver"),
    (700, "in", "income", "Money Received"),
]


def _print(columns: list[tuple[str, int, str]], newest_first: bool = False) -> list[str]:
    """Text as the PDF reader returns it: numbers end under the heading, words start under it."""
    balance, lines = 1000.0, []
    for i, (day, clock, kind, party, in_, out, fee) in enumerate(MOVES):
        balance += in_ - out - fee
        amount = in_ or out
        value = {
            "sl": str(i + 1),
            "date": f"{day:02d}/11/2026",
            "both": f"{day:02d}/11/2026 {clock}",
            "iso": f"2026-11-{day:02d}",
            "time": clock,
            "id": f"73ABCD{i:02d}",
            "kind": kind,
            "party": party,
            "side": "Cr" if in_ else "Dr",
            "in": f"{in_:,.2f}" if in_ else "",
            "out": f"{out:,.2f}" if out else "",
            "fee": f"{fee:,.2f}",
            "amount": f"{amount:,.2f}",
            "signed": f"{'+' if in_ else '-'}{amount:,.2f}",
            "balance": f"{balance:,.2f}",
            "status": "Success",
        }
        line = ""
        for key, end, heading in columns:
            text = value[key]
            right = key in {"in", "out", "fee", "amount", "signed", "balance"}
            start = end - len(text) if right else end - len(heading)
            line = line.ljust(start) + text
        lines.append(line)
    head = ""
    for _, end, heading in columns:
        head = head.ljust(end - len(heading)) + heading
    body = lines[::-1] if newest_first else lines
    return ["Wallet Statement\nSAMPLE CUSTOMER\n" + "\n".join([head, "", *body, "Page 1 of 1"])]


LAYOUTS = {
    "nagad export columns": (
        [("sl", 4, "SL"), ("date", 16, "Txn Date"), ("time", 30, "Txn Time"), ("id", 40, "Txn ID"),
         ("kind", 60, "Txn Type"), ("party", 84, "Txn With"), ("side", 104, "Dr/Cr"),
         ("amount", 124, "Amount (BDT)"), ("fee", 136, "Fee"), ("balance", 156, "Balance (BDT)"),
         ("status", 168, "Status")], False),
    "debit and credit, newest first": (
        [("both", 14, "Date & Time"), ("kind", 40, "Transaction Type"), ("id", 60, "Transaction ID"),
         ("party", 76, "Account"), ("out", 98, "Debit"), ("in", 114, "Credit"),
         ("fee", 126, "Charge"), ("balance", 142, "Balance")], True),
    "signed amount": (
        [("iso", 6, "Date"), ("time", 20, "Time"), ("kind", 30, "Type"), ("party", 60, "Details"),
         ("id", 76, "TxnID"), ("signed", 98, "Amount"), ("fee", 110, "Fee"),
         ("balance", 130, "Balance")], True),
    "amount with no direction": (
        [("both", 6, "Date"), ("kind", 30, "Type"), ("party", 60, "Details"), ("id", 76, "TxnID"),
         ("amount", 98, "Amount"), ("fee", 110, "Fee"), ("balance", 130, "Balance")], True),
}  # fmt: skip


@pytest.mark.parametrize("name", LAYOUTS)
def test_other_wallet_layouts(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    columns, newest_first = LAYOUTS[name]
    pages = _print(columns, newest_first)
    monkeypatch.setattr(wallet_statement, "_pages", lambda d, p: pages)
    found = parse_statement(b"%PDF")
    assert [(t.amount_bdt, t.direction, t.type, t.counterparty) for t in found] == EXPECTED
    assert [t.txn_id for t in found] == [f"73ABCD{i:02d}" for i in range(8)]
    assert (found[1].date.day, found[1].date.hour, found[1].date.minute) == (3, 14, 20)
    assert all(t.confidence > 0.9 for t in found[1:])
    # one edited amount no longer fits the balance beside it, so it is not counted
    edited = [pages[0].replace("12,500.00", "92,500.00")]
    monkeypatch.setattr(wallet_statement, "_pages", lambda d, p: edited)
    amounts = [t.amount_bdt for t in parse_statement(b"%PDF")]
    assert len(amounts) == len(EXPECTED) - 1 and not {12500, 92500} & set(amounts)


def test_edited_first_row_is_caught_by_the_opening_balance(monkeypatch: pytest.MonkeyPatch) -> None:
    [page] = _print(LAYOUTS["nagad export columns"][0])
    for opening in ("Opening Balance   1,000.00\n", ""):
        text = opening + page.replace("  5,000.00", " 95,000.00")
        monkeypatch.setattr(wallet_statement, "_pages", lambda d, p, text=text: [text])
        first = parse_statement(b"%PDF")[0]
        if opening:  # the edited row is gone
            assert first.amount_bdt == 650
        else:  # nothing to compare with, so the borrower's reviewer sees it marked
            assert (first.amount_bdt, first.confidence) == (95000, 0.6)


def test_statement_without_balances_is_marked_for_checking(monkeypatch: pytest.MonkeyPatch) -> None:
    columns = LAYOUTS["debit and credit, newest first"][0][:-1]
    monkeypatch.setattr(wallet_statement, "_pages", lambda d, p: _print(columns))
    found = parse_statement(b"%PDF")
    assert [(t.amount_bdt, t.direction) for t in found] == [row[:2] for row in EXPECTED]
    assert all(t.confidence < 0.7 for t in found)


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

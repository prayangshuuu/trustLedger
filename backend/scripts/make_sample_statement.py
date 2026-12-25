"""Writes the made-up bKash statement used by the sample accounts and the tests.

    uv run --with fpdf2 python backend/scripts/make_sample_statement.py

It copies only the table layout of a bKash customer statement. Every person, shop and number in it is
invented, and every page says so. Password: 01000000000.
"""

import random
from datetime import datetime
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import AccessPermission, EncryptionMethod

ROOT = Path(__file__).resolve().parents[2]
TARGETS = ("apps/borrower/public/demo", "apps/mobile/assets/demo")
PASSWORD = "01000000000"
RIGHT = {"Out": 400, "In": 455, "Charge/Fee": 510, "Balance": 565}


def build_rows() -> list[tuple[datetime, str, str, float, float, float]]:
    rng = random.Random(7)
    rows = []

    def add(
        day: datetime, kind: str, details: str, out: float = 0, in_: float = 0, fee: float = 0
    ) -> None:
        trx = "SMP" + "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(7))
        rows.append((day, kind, f"{details} / TRX ID: {trx}", out, in_, fee))

    for month in range(6, 12):

        def at(day: int, hour: int, month: int = month) -> datetime:
            return datetime(2026, month, day, hour, rng.randrange(60), rng.randrange(60))

        add(at(2, 10), "Received Money", "01000000200", in_=15500)
        add(at(6, 19), "Pay Bill", "Sample Electricity Co", out=rng.randrange(1050, 1350))
        add(at(9, 20), "Mobile Recharge", PASSWORD, out=199)
        add(at(23, 20), "Mobile Recharge", PASSWORD, out=199)
        add(at(12, 11), "Send Money", "01000000101", out=3000, fee=5)
        add(at(15, 12), "Savings", "Sample Deposit Scheme", out=1000)
        add(at(18, 17), "Cash Out", "Sample Agent Point-AG0001 / 01000000400", out=3000, fee=55.5)
        for day in (4, 11, 20, 27):
            add(
                at(day, 18),
                "Payment",
                "SAMPLE GROCERY SHOP-MP0001 / 01000000300",
                out=rng.randrange(250, 900),
            )
    return sorted(rows)


def main() -> None:
    pdf = FPDF(unit="pt", format="A4")
    pdf.set_auto_page_break(False)
    pdf.set_creation_date(datetime(2026, 12, 1))
    pdf.set_encryption(
        owner_password="sample-owner",
        user_password=PASSWORD,
        encryption_method=EncryptionMethod.RC4,
        permissions=AccessPermission.all(),
    )
    rows, balance = build_rows(), 1200.0

    def text(x: float, y: float, value: str, right: bool = False) -> None:
        pdf.text(x - pdf.get_string_width(value) if right else x, y, value)

    y = 1000.0
    page = 0
    for day, kind, details, out, in_, fee in rows:
        if y > 780:
            pdf.add_page()
            page += 1
            pdf.set_font("Helvetica", size=8)
            text(30, 30, "Sample statement with made-up data. Not issued by bKash Limited.")
            y = 60.0
            if page == 1:
                for label, value in (
                    ("bKash Account Number", PASSWORD),
                    ("Statement Period", "01 Jun 2026 to 30 Nov 2026"),
                    ("Opening Balance", f"{balance:,.2f}"),
                ):
                    text(30, y, label)
                    text(170, y, value)
                    y += 14
                y += 10
            for x, label in ((30, "Date"), (90, "Transaction Type"), (185, "Transaction Details")):
                text(x, y, label)
            for label, x in RIGHT.items():
                text(x, y, label, right=True)
            y += 18
        balance = round(balance + in_ - out - fee, 2)
        text(30, y, f"{day:%d-%b-%y}")
        text(90, y, kind)
        first, _, trx = details.rpartition(" / ")
        text(185, y, first + " /")
        for label, value in (("Out", out), ("In", in_), ("Charge/Fee", fee), ("Balance", balance)):
            if value or label == "Balance":
                text(RIGHT[label], y, f"{value:,.2f}", right=True)
        text(30, y + 10, f"{day:%I:%M:%S %p}")
        text(185, y + 10, trx)
        y += 24
    for target in TARGETS:
        pdf_path = ROOT / target / "bkash_statement.pdf"
        pdf.output(str(pdf_path))
        print(pdf_path, pdf_path.stat().st_size, f"{len(rows)} rows, final balance {balance}")


if __name__ == "__main__":
    main()

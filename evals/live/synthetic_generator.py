"""Synthetic applicants for the live AI evaluation.

Every applicant starts as a list of true transactions. Those are then *rendered* into the message
styles people really have on their phones (bKash, Nagad, Rocket, bank alerts, Bangla), mixed with
adverts, bill reminders, OTPs and personal texts, and packed as an XML, CSV or text export. A few
messages per applicant use wording the rule parser has never seen, so the language model must read
them. Bills are rendered to photos by ``render_bills.mjs``. The renderer never consults the parser.
"""

from __future__ import annotations

import csv
import io
import json
import random
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from app.core.decision import score_applicant
from app.parsers.features import extract_features
from app.parsers.sms import Transaction

IMAGES_DIR = Path(__file__).resolve().parent / "images"
BASE = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

PROFILES: list[dict[str, Any]] = [
    # 1-5: High-performing urban & rural borrowers (steady salary, on-time bills, savings)
    {
        "id": "live_user_01",
        "name": "Nasreen Akhtar",
        "gender": "F",
        "region": "urban",
        "group": "F_urban",
        "months": 8,
        "monthly_inflow": 28000.0,
        "has_bills": True,
        "bill_provider": "DESCO",
        "bill_amount": 1650.0,
        "bill_on_time": True,
        "savings_monthly": 2000.0,
        "sends_home": 0.0,
        "bhorsha": None,
    },
    {
        "id": "live_user_02",
        "name": "Tariqul Islam",
        "gender": "M",
        "region": "urban",
        "group": "M_urban",
        "months": 12,
        "monthly_inflow": 35000.0,
        "has_bills": True,
        "bill_provider": "DPDC",
        "bill_amount": 2200.0,
        "bill_on_time": True,
        "savings_monthly": 3500.0,
        "sends_home": 5000.0,
        "bhorsha": None,
    },
    {
        "id": "live_user_03",
        "name": "Rasheda Begum",
        "gender": "F",
        "region": "rural",
        "group": "F_rural",
        "months": 6,
        "monthly_inflow": 18000.0,
        "has_bills": True,
        "bill_provider": "BREB",
        "bill_amount": 750.0,
        "bill_on_time": True,
        "savings_monthly": 1500.0,
        "sends_home": 0.0,
        "bhorsha": 78.0,
    },
    {
        "id": "live_user_04",
        "name": "Anisur Rahman",
        "gender": "M",
        "region": "rural",
        "group": "M_rural",
        "months": 10,
        "monthly_inflow": 22000.0,
        "has_bills": True,
        "bill_provider": "NESCO",
        "bill_amount": 950.0,
        "bill_on_time": True,
        "savings_monthly": 1800.0,
        "sends_home": 3000.0,
        "bhorsha": None,
    },
    {
        "id": "live_user_05",
        "name": "Shirin Sultana",
        "gender": "F",
        "region": "urban",
        "group": "F_urban",
        "months": 7,
        "monthly_inflow": 24000.0,
        "has_bills": True,
        "bill_provider": "DESCO",
        "bill_amount": 1400.0,
        "bill_on_time": True,
        "savings_monthly": 1200.0,
        "sends_home": 0.0,
        "bhorsha": None,
    },
    # 6-10: Moderate risk profiles (fluctuating cash-in, occasional late bills)
    {
        "id": "live_user_06",
        "name": "Kamal Hossain",
        "gender": "M",
        "region": "urban",
        "group": "M_urban",
        "months": 9,
        "monthly_inflow": 19000.0,
        "has_bills": True,
        "bill_provider": "TITAS",
        "bill_amount": 1080.0,
        "bill_on_time": False,
        "savings_monthly": 500.0,
        "sends_home": 4000.0,
        "bhorsha": None,
    },
    {
        "id": "live_user_07",
        "name": "Parveen Banu",
        "gender": "F",
        "region": "rural",
        "group": "F_rural",
        "months": 5,
        "monthly_inflow": 14000.0,
        "has_bills": True,
        "bill_provider": "BREB",
        "bill_amount": 620.0,
        "bill_on_time": True,
        "savings_monthly": 400.0,
        "sends_home": 0.0,
        "bhorsha": 65.0,
    },
    {
        "id": "live_user_08",
        "name": "Zahid Hasan",
        "gender": "M",
        "region": "rural",
        "group": "M_rural",
        "months": 6,
        "monthly_inflow": 16000.0,
        "has_bills": True,
        "bill_provider": "BREB",
        "bill_amount": 800.0,
        "bill_on_time": False,
        "savings_monthly": 600.0,
        "sends_home": 2500.0,
        "bhorsha": None,
    },
    {
        "id": "live_user_09",
        "name": "Meherun Nesa",
        "gender": "F",
        "region": "urban",
        "group": "F_urban",
        "months": 11,
        "monthly_inflow": 21000.0,
        "has_bills": True,
        "bill_provider": "WASA",
        "bill_amount": 950.0,
        "bill_on_time": True,
        "savings_monthly": 800.0,
        "sends_home": 0.0,
        "bhorsha": None,
    },
    {
        "id": "live_user_10",
        "name": "Biplob Chandra",
        "gender": "M",
        "region": "urban",
        "group": "M_urban",
        "months": 7,
        "monthly_inflow": 23000.0,
        "has_bills": True,
        "bill_provider": "DPDC",
        "bill_amount": 1750.0,
        "bill_on_time": True,
        "savings_monthly": 1000.0,
        "sends_home": 3000.0,
        "bhorsha": None,
    },
    # 11-15: Thin-file / Bhorsha psychometric users (short history, reliance on Bhorsha)
    {
        "id": "live_user_11",
        "name": "Sabina Yeasmin",
        "gender": "F",
        "region": "rural",
        "group": "F_rural",
        "months": 2,  # < 3 months => requires Bhorsha
        "monthly_inflow": 12000.0,
        "has_bills": False,
        "bill_provider": None,
        "bill_amount": 0.0,
        "bill_on_time": False,
        "savings_monthly": 0.0,
        "sends_home": 0.0,
        "bhorsha": 82.0,
    },
    {
        "id": "live_user_12",
        "name": "Asaduzzaman Noor",
        "gender": "M",
        "region": "rural",
        "group": "M_rural",
        "months": 2,
        "monthly_inflow": 15000.0,
        "has_bills": False,
        "bill_provider": None,
        "bill_amount": 0.0,
        "bill_on_time": False,
        "savings_monthly": 0.0,
        "sends_home": 0.0,
        "bhorsha": 74.0,
    },
    {
        "id": "live_user_13",
        "name": "Farzana Haque",
        "gender": "F",
        "region": "urban",
        "group": "F_urban",
        "months": 4,
        "monthly_inflow": 17000.0,
        "has_bills": True,
        "bill_provider": "DESCO",
        "bill_amount": 1100.0,
        "bill_on_time": True,
        "savings_monthly": 500.0,
        "sends_home": 0.0,
        "bhorsha": 85.0,
    },
    {
        "id": "live_user_14",
        "name": "Shahidul Alam",
        "gender": "M",
        "region": "urban",
        "group": "M_urban",
        "months": 4,
        "monthly_inflow": 26000.0,
        "has_bills": True,
        "bill_provider": "DPDC",
        "bill_amount": 1900.0,
        "bill_on_time": True,
        "savings_monthly": 1500.0,
        "sends_home": 4000.0,
        "bhorsha": 70.0,
    },
    {
        "id": "live_user_15",
        "name": "Jannatul Ferdous",
        "gender": "F",
        "region": "rural",
        "group": "F_rural",
        "months": 5,
        "monthly_inflow": 16000.0,
        "has_bills": True,
        "bill_provider": "BREB",
        "bill_amount": 550.0,
        "bill_on_time": True,
        "savings_monthly": 800.0,
        "sends_home": 0.0,
        "bhorsha": 79.0,
    },
    # 16-20: Higher risk / low income / irregular profiles
    {
        "id": "live_user_16",
        "name": "Alamin Sheikh",
        "gender": "M",
        "region": "rural",
        "group": "M_rural",
        "months": 6,
        "monthly_inflow": 8500.0,
        "has_bills": True,
        "bill_provider": "BREB",
        "bill_amount": 750.0,
        "bill_on_time": False,
        "savings_monthly": 0.0,
        "sends_home": 0.0,
        "bhorsha": 42.0,
    },
    {
        "id": "live_user_17",
        "name": "Ruma Pal",
        "gender": "F",
        "region": "rural",
        "group": "F_rural",
        "months": 5,
        "monthly_inflow": 9000.0,
        "has_bills": True,
        "bill_provider": "BREB",
        "bill_amount": 680.0,
        "bill_on_time": False,
        "savings_monthly": 0.0,
        "sends_home": 0.0,
        "bhorsha": 48.0,
    },
    {
        "id": "live_user_18",
        "name": "Sujon Mia",
        "gender": "M",
        "region": "urban",
        "group": "M_urban",
        "months": 7,
        "monthly_inflow": 11000.0,
        "has_bills": True,
        "bill_provider": "TITAS",
        "bill_amount": 1080.0,
        "bill_on_time": False,
        "savings_monthly": 0.0,
        "sends_home": 1000.0,
        "bhorsha": None,
    },
    {
        "id": "live_user_19",
        "name": "Kohinoor Begum",
        "gender": "F",
        "region": "urban",
        "group": "F_urban",
        "months": 8,
        "monthly_inflow": 12500.0,
        "has_bills": True,
        "bill_provider": "DESCO",
        "bill_amount": 1350.0,
        "bill_on_time": False,
        "savings_monthly": 200.0,
        "sends_home": 0.0,
        "bhorsha": 55.0,
    },
    {
        "id": "live_user_20",
        "name": "Manik Hossain",
        "gender": "M",
        "region": "rural",
        "group": "M_rural",
        "months": 6,
        "monthly_inflow": 10500.0,
        "has_bills": True,
        "bill_provider": "BREB",
        "bill_amount": 820.0,
        "bill_on_time": False,
        "savings_monthly": 100.0,
        "sends_home": 500.0,
        "bhorsha": None,
    },
]

STYLES = ("bkash", "nagad", "bank", "rocket", "bangla")
FORMATS = ("xml", "csv", "txt")


def _tk(v: float) -> str:
    return f"{v:,.2f}"


def render_sms(kind: str, style: str, t: Transaction, trx: str) -> str:
    """One message in the wording of the given service."""
    d = t.date
    slash = d.strftime("%d/%m/%Y %H:%M")
    mon = d.strftime("%d-%b-%y").upper()
    a, who = _tk(t.amount_bdt), t.counterparty or ""
    bal = _tk(t.amount_bdt * 0.4 + 812.5)
    if style == "bangla":
        bn, day = a.translate(BN), slash.translate(BN)
        return {
            "salary": f"আপনার অ্যাকাউন্টে বেতন বাবদ {bn} টাকা জমা হয়েছে। TrxID {trx} {day}",
            "recharge": f"রিচার্জ সফল! ০১৭১২৩৪৫৬৭৮ নম্বরে {bn} টাকা রিচার্জ হয়েছে। TrxID {trx} {day}",
            "bill": f"{who} বিল পরিশোধ সফল। পরিমাণ {bn} টাকা। TrxID {trx} {day}",
            "send": f"টাকা পাঠানো সফল। {bn} টাকা, প্রাপক ০১৮৯৯৮৮৭৭৬৬। TrxID {trx} {day}",
            "savings": f"ডিপিএস কিস্তি {bn} টাকা জমা দেওয়া সফল। TrxID {trx} {day}",
        }[kind]
    if style == "nagad":
        title, party = {
            "salary": ("Money Received.", f"Sender: {who}\nRef: Salary"),
            "recharge": ("Mobile Recharge Successful.", "Number: 01712345678"),
            "bill": ("Bill Payment Successful.", f"Biller: {who}"),
            "send": ("Send Money Successful.", "Receiver: 01899887766"),
            "savings": ("DPS Installment Successful.", f"Scheme: {who}"),
        }[kind]
        return f"{title}\nAmount: Tk {a}\n{party}\nTxnID: {trx}\nBalance: Tk {bal}\n{slash}"
    if style == "bank":
        return {
            "salary": f"A/C ***4521 credited BDT {a} on {mon} by SALARY {who}. Avl Bal BDT {bal}",
            "recharge": f"BDT {a} debited from A/C ***4521 on {mon} for Mobile Recharge. Avl Bal BDT {bal}",
            "bill": f"BDT {a} debited from A/C ***4521 on {mon} for {who} bill payment. Avl Bal BDT {bal}",
            "send": f"BDT {a} debited from A/C ***4521 on {mon} for transfer to A/C ***8810. Avl Bal BDT {bal}",
            "savings": f"BDT {a} debited from A/C ***4521 on {mon} for DPS installment. Avl Bal BDT {bal}",
        }[kind]
    if style == "rocket":
        when = d.strftime("%d-%b-%Y %I:%M:%S %p")
        return {
            "salary": f"Tk{a} received from A/C:***882 Salary {who}. Fee:Tk.00, Balance:Tk{bal}. TxnId:{trx} Date:{when}",
            "recharge": f"Tk{a} Top-Up/Recharge to 01712345678 successful. Balance:Tk{bal}. TxnId:{trx} Date:{when}",
            "bill": f"Bill payment Tk{a} to {who} successful. Fee:Tk5.00, Balance:Tk{bal}. TxnId:{trx} Date:{when}",
            "send": f"Send Money Tk{a} to A/C:***776 successful. Fee:Tk5.00, Balance:Tk{bal}. TxnId:{trx} Date:{when}",
            "savings": f"DPS deposit Tk{a} to {who} successful. Balance:Tk{bal}. TxnId:{trx} Date:{when}",
        }[kind]
    return {
        "salary": f"You have received Tk {a} from {who}. Ref Salary. Fee Tk 0.00. Balance Tk {bal}. TrxID {trx} at {slash}",
        "recharge": f"Mobile Recharge Tk {a} to 01712345678 successful. Balance Tk {bal}. TrxID {trx} at {slash}",
        "bill": f"Bill successfully paid. Biller: {who}. Amount: Tk {a}. Fee: Tk 5.00. TrxID {trx} at {slash}",
        "send": f"Send Money Tk {a} to 01899887766 successful. Ref 1. Fee Tk 5.00. Balance Tk {bal}. TrxID {trx} at {slash}",
        "savings": f"Payment of Tk {a} to {who} Savings is successful. Balance Tk {bal}. TrxID {trx} at {slash}",
    }[kind]


def render_novel(i: int, t: Transaction, trx: str) -> str:
    """Wording outside every rule, for the language model."""
    day = t.date.strftime("%d %b %Y")
    a, who = f"{t.amount_bdt:,.0f}", t.counterparty
    return [
        f"৳{a} has landed in your wallet, sent by {who}. {day}. Code {trx}",
        f"Tk {a} has gone out of your wallet to {who} on {day}. Code {trx}",
        f"{who} আপনাকে {a.translate(BN)} টাকা দিয়েছেন, {t.date.strftime('%d/%m/%Y').translate(BN)}। কোড {trx}",
    ][i]


def decoys(p: dict[str, Any], month: datetime) -> list[tuple[datetime, str]]:
    """Messages that mention money but moved none. Counting any of them is an error."""
    biller = p["bill_provider"] or "DESCO"
    amt = p["bill_amount"] or 900.0
    return [
        (
            month.replace(day=3),
            "Recharge Tk 50 and get 5GB bonus! Offer valid till 30 days. Dial *121#",
        ),
        (
            month.replace(day=8),
            f"Your {biller} bill of Tk {_tk(amt)} is due on {month.strftime('25/%m/%Y')}. Please pay in time to avoid disconnection.",
        ),
        (month.replace(day=14), "Get 20 Tk cashback on bill payment above Tk 500! T&C apply."),
        (month.replace(day=16), "Your OTP is 482913 for payment of Tk 500.00. Do not share it."),
        (month.replace(day=20), "Bhai kal ashbo, 7 tay dekha hobe."),
        (month.replace(day=24), "সঞ্চয় করুন! ডিপিএস খুললেই ৫০০ টাকা বোনাস। অফার সীমিত সময়ের।"),
    ]


def build_export(messages: list[tuple[datetime, str]], fmt: str) -> tuple[str, str]:
    """(filename, content) in a format borrowers upload."""
    if fmt == "xml":
        rows = "".join(
            f'<sms address="MFS" date="{int(d.timestamp() * 1000)}" body={quoteattr(b, {chr(10): "&#10;"})} />\n'
            for d, b in messages
        )
        return "sms.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<smses>\n{rows}</smses>'
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Date", "Address", "Body"])
        writer.writerows([d.strftime("%Y-%m-%d %H:%M:%S"), "MFS", b] for d, b in messages)
        return "sms.csv", buf.getvalue()
    return "sms.txt", "\n\n".join(b for _, b in messages)


def build_applicant(n: int, p: dict[str, Any]) -> dict[str, Any]:
    rng = random.Random(p["id"])
    style, fmt = STYLES[n % len(STYLES)], FORMATS[n % len(FORMATS)]
    truth: list[Transaction] = []
    messages: list[tuple[datetime, str]] = []

    def add(
        date: datetime,
        amount: float,
        direction: str,
        type_: str,
        who: str,
        kind: str,
        novel: int = -1,
    ) -> None:
        trx = f"{rng.choice('ABCDEFGH')}{len(truth):03d}{rng.randrange(10**5):05d}K"
        t = Transaction(
            date=date, amount_bdt=amount, direction=direction, type=type_,
            counterparty=who, txn_id=trx, raw_hash=f"truth_{trx}", confidence=1.0,
        )  # fmt: skip
        truth.append(t)
        body = render_novel(novel, t, trx) if novel >= 0 else render_sms(kind, style, t, trx)
        messages.append((date, body))

    months = p["months"]
    for m in range(months):
        index = BASE.year * 12 + BASE.month - 1 - (months - 1 - m)
        month = datetime(index // 12, index % 12 + 1, 1, 10, tzinfo=UTC)

        def on(day: int, month: datetime = month) -> datetime:
            return month.replace(day=day, hour=rng.randrange(8, 21), minute=rng.randrange(60))

        spread = 0.05 if p["bill_on_time"] else 0.3
        pay = float(round(p["monthly_inflow"] * rng.uniform(1 - spread, 1 + spread) / 50) * 50)
        add(on(5), pay, "in", "income", "AKIJ TEXTILE", "salary")
        add(on(12), float(rng.choice((50, 100, 199, 250))), "out", "recharge", "GP", "recharge")
        if p["has_bills"]:
            # good payers slip occasionally, late payers sometimes pay on time
            late = rng.random() < (0.1 if p["bill_on_time"] else 0.75)
            add(
                on(27 if late else 18),
                p["bill_amount"],
                "out",
                "bill",
                p["bill_provider"],
                "bill",
            )
        if p["sends_home"]:
            add(on(10), p["sends_home"], "out", "transfer", "Family", "send")
        if p["savings_monthly"]:
            add(on(22), p["savings_monthly"], "out", "savings", "BRAC Bank DPS", "savings")
        if m >= months - 2:  # the two newest months carry unfamiliar wording
            i = (n + m) % 3
            who = ("Karim Store", "Rahima Tailors", "সালমা বেগম")[i]
            add(
                on(15),
                float(rng.randrange(3, 30) * 100),
                "out" if i == 1 else "in",
                "transfer",
                who,
                "",
                i,
            )
        messages.extend(decoys(p, month) if m == months - 1 else decoys(p, month)[:3])

    messages.sort(key=lambda x: x[0])
    truth.sort(key=lambda t: t.date)
    bill = None
    if p["has_bills"]:
        bill = {
            "document_type": "utility_bill",
            "provider": p["bill_provider"],
            "amount_bdt": float(p["bill_amount"]),
            "due_date": f"2026-10-{rng.choice((20, 22, 25)):02d}",
            "bill_month": "September 2026",
            "paid": bool(n % 2),
            "customer": p["name"],
            "account": str(rng.randrange(10**7, 10**8)),
            "layout": n % 3,
        }
    extracted = extract_features(
        transactions=truth,
        requested_amount_bdt=15000.0,
        ocr_bills=[bill] if bill else None,
    )
    features = dict(extracted.features)
    if p["bhorsha"] is not None:
        features["bhorsha_score"] = float(p["bhorsha"])
    decision = score_applicant(features, group=p["group"])
    filename, content = build_export(messages, fmt)
    return {
        "user_id": p["id"],
        "group": p["group"],
        "style": style,
        "export_name": filename,
        "export": content,
        "bill": bill,
        "bill_image": str(IMAGES_DIR / f"{p['id']}.jpg") if bill else None,
        "true_transactions": truth,
        "true_features": features,
        "true_approved": decision.approved,
        "true_score": decision.score,
    }


def generate_synthetic_cohort() -> list[dict[str, Any]]:
    """The 20 applicants. Same output on every run."""
    return [build_applicant(n, p) for n, p in enumerate(PROFILES)]


if __name__ == "__main__":
    # node evals/live/render_bills.mjs reads this file and writes the photos
    specs = [{"id": u["user_id"], **u["bill"]} for u in generate_synthetic_cohort() if u["bill"]]
    IMAGES_DIR.mkdir(exist_ok=True)
    (IMAGES_DIR / "bills.json").write_text(json.dumps(specs, ensure_ascii=False, indent=2))
    print(f"Wrote {len(specs)} bill specifications to {IMAGES_DIR / 'bills.json'}")

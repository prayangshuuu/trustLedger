"""Real-world message styles, notices that moved no money, and export timestamps."""

from datetime import UTC, datetime

import pytest
from app.parsers import sms
from app.parsers.features import is_family_transfer
from app.parsers.sms import extract_records, find_date, is_notice, parse_sms, parse_upload


@pytest.mark.parametrize(
    "text",
    [
        "Your DESCO bill of Tk 1,450.00 is due on 25/10/2026. Please pay to avoid disconnection.",
        "Recharge Tk 50 and get 5GB bonus! Offer valid till 31/10/2026.",
        "Get 20 Tk cashback on DESCO bill payment. T&C apply.",
        "We have not received your WASA bill payment of Tk 700.",
        "Your OTP is 482913 for payment of Tk 500.00.",
        "আপনার বিদ্যুৎ বিল ১,২০০ টাকা বকেয়া। শেষ তারিখ ২৫/১০/২০২৬",
    ],
)
def test_notices_never_become_payments(text: str) -> None:
    assert is_notice(text)
    assert parse_upload(text, use_llm_fallback=False) == []


def test_real_payments_that_mention_offers_are_kept() -> None:
    text = "Cashback received Tk 20.00 for bill payment offer. TrxID AB12 at 05/10/2026 10:00"
    assert not is_notice(text)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("on 05-OCT-26.", datetime(2026, 10, 5, 12, tzinfo=UTC)),
        ("5 October 2026", datetime(2026, 10, 5, 12, tzinfo=UTC)),
        ("Date:05-Oct-2026 06:30:12 PM", datetime(2026, 10, 5, 18, 30, tzinfo=UTC)),
        ("05/10/2026 12:15 AM", datetime(2026, 10, 5, 0, 15, tzinfo=UTC)),
        ("2026-10-05T18:30:00", datetime(2026, 10, 5, 18, 30, tzinfo=UTC)),
        ("5 অক্টোবর 2026", datetime(2026, 10, 5, 12, tzinfo=UTC)),
        ("Tk 1,450.00 only", None),
        ("32/13/2026", None),
    ],
)
def test_find_date(text: str, expected: datetime | None) -> None:
    assert find_date(text) == expected


@pytest.mark.parametrize(
    ("text", "amount", "direction", "type_"),
    [
        ("A/C *4521 credited BDT 28,000.00 on 05-OCT-26 by SALARY", 28000, "in", "income"),
        ("BDT 1,650 debited from A/C *4521 on 05-OCT-26 for DESCO bill", 1650, "out", "bill"),
        ("Tk3,000.00 withdrawn from A/C *4521 on 05-OCT-26", 3000, "out", "transfer"),
        ("টাকা পাঠানো সফল। ৩,০০০.০০ টাকা, প্রাপক ০১৮৯৯৮৮৭৭৬৬। ০৫/১০/২০২৬", 3000, "out", "transfer"),
        ("Send Money Tk 500 to Billal successful on 05/10/2026", 500, "out", "transfer"),
    ],
)
def test_styles(text: str, amount: float, direction: str, type_: str) -> None:
    [t] = parse_upload(text, use_llm_fallback=False)
    assert (t.amount_bdt, t.direction, t.type) == (amount, direction, type_)
    assert t.date.date().isoformat() == "2026-10-05"


def test_nagad_block_in_a_text_file_is_one_message() -> None:
    block = "Money Received.\nAmount: Tk 5,000.00\nSender: 017\nTxnID: 71X\nBalance: Tk 9.00\n05/10/2026 18:30"
    [t] = parse_upload(block + "\n\nSee you tomorrow", "a.txt", use_llm_fallback=False)
    assert (t.amount_bdt, t.direction, t.txn_id) == (5000.0, "in", "71X")


def test_export_timestamp_is_used_when_the_message_has_no_date() -> None:
    xml = (
        '<smses><sms date="1790000000000" body="Mobile Recharge Tk 50 successful"/>'
        '<sms date="1791000000000" body="Mobile Recharge Tk 50 successful"/></smses>'
    )
    dates = [t.date for t in parse_upload(xml, "a.xml", use_llm_fallback=False)]
    assert [int(d.timestamp()) for d in dates] == [1790000000, 1791000000]
    csv = "Date,Body\n2026-09-07 08:00:00,Mobile Recharge Tk 50 successful\n"
    assert extract_records(csv, "a.csv")[0].received_at == datetime(2026, 9, 7, 8, tzinfo=UTC)


def test_undated_message_is_flagged_for_review() -> None:
    [t] = parse_upload("Mobile Recharge Tk 50 successful", use_llm_fallback=False)
    assert t.confidence < 0.70


def test_truncated_xml_still_yields_messages() -> None:
    assert sms.extract_messages_from_export('<smses><sms body="A &amp; B 5"/>', "a.xml") == [
        "A & B 5"
    ]


@pytest.mark.parametrize(
    ("text", "family"),
    [
        ("Send Money Tk 500 to Billal successful on 05/10/2026", True),
        ("টাকা পাঠানো সফল। ৩,০০০.০০ টাকা, প্রাপক ০১৮৯৯৮৮৭৭৬৬। ০৫/১০/২০২৬", True),
        ("Cash Out Tk 2,000.00 from Agent 01711998877 successful. TrxID CO1 on 08/11/2026", False),
        ("Payment Tk 850.00 to SHWAPNO SUPER SHOP successful. TrxID PM1 on 14/10/2026", False),
        ("Tk3,000.00 withdrawn from A/C *4521 on 05-OCT-26", False),
        ("Your wallet was debited Tk 410 for Online Purchase XYZ.", False),
    ],
)
def test_only_money_sent_to_people_counts_as_supporting_family(text: str, family: bool) -> None:
    assert is_family_transfer(parse_sms(text)) is family


NAGAD = [
    ("Money Received.\nAmount: Tk 5,500.00\nSender: 01712345678\nRef: rent", 5500, "in", "transfer", "Agent / Sender"),
    ("Cash In Received.\nAmount: Tk 2000.00\nUddokta: 01812345678", 2000, "in", "transfer", "Agent / Sender"),
    ("Add Money from Bank is Successful.\nFrom: Sample Bank\nAmount: Tk 1500.00", 1500, "in", "transfer", "Add Money"),
    ("Cash Out Successful.\nAmount: Tk 3000.00\nUddokta: 01812345678\nFee: Tk 37.47", 3000, "out", "transfer", "Cash out"),
    ("Send Money Successful.\nAmount: Tk 1000.00\nReceiver: 01912345678\nFee: Tk 5.00", 1000, "out", "transfer", "Receiver"),
    ("Mobile Recharge Successful.\nAmount: Tk 199.00\nMobile: 01712345678", 199, "out", "recharge", "Mobile Airtime"),
    ("Bill Pay Successful.\nBiller: DPDC\nAmount: Tk 900.00\nFee: Tk 0.00", 900, "out", "bill", "DPDC"),
    ("Payment to 'SAMPLE SHOP' is Successful.\nAmount: Tk 650.00", 650, "out", "transfer", "Payment: SAMPLE SHOP"),
    ("Merchant Payment Successful.\nMerchant: SAMPLE SHOP\nAmount: Tk 450.00", 450, "out", "transfer", "Payment: SAMPLE SHOP"),
    ("আপনি ৳৫০০.০০ পেয়েছেন।\nপ্রেরক: 01712345678", 500, "in", "transfer", "Agent / Sender"),
]  # fmt: skip


@pytest.mark.parametrize("gap", ["\n", "\n\n"])
def test_nagad_receipts_pasted_together(gap: str) -> None:
    """Shop payments and added money used to be unread, and added money counted as spending."""
    text = gap.join(
        f"{body}\nTxnID: 73ABCD{i:02d}\nBalance: Tk 9,999.00\n{i + 1:02d}/11/2026 10:0{i}"
        for i, (body, *_) in enumerate(NAGAD)
    )
    found = parse_upload(text, "nagad.txt", use_llm_fallback=False)
    got = [(t.amount_bdt, t.direction, t.type, t.counterparty) for t in found]
    assert got == [tuple(row[1:]) for row in NAGAD]
    assert [t.date.day for t in found] == list(range(1, 11))
    assert all(t.confidence > 0.9 for t in found)

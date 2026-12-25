"""Bill numbers come from the printed text and are never trusted without confirmation."""

from pathlib import Path
from typing import Any

import pytest
from app.parsers import ocr, printed_text
from app.parsers.features import bill_due_date
from app.parsers.printed_text import PrintedText, check_fields

IMAGES = Path(__file__).resolve().parents[2] / "evals" / "live" / "images"


def bill(**kw: Any) -> dict[str, Any]:
    base = {
        "document_type": "utility_bill",
        "provider": "DESCO",
        "amount_bdt": 2200.0,
        "due_date": "25/10/2026",
        "confidence": 0.95,
    }
    return base | kw


GOOD = "DPDC\nNet 2,090.00\nVAT 110.00\nTotal 2,200.00\nDue 25/10/2026\nLate 2,310.00"


def test_confirmed_fields_keep_their_confidence_and_provider_is_corrected() -> None:
    out = check_fields(bill(), PrintedText((GOOD, GOOD)))
    assert (out["amount_bdt"], out["due_date"], out["provider"]) == (2200.0, "2026-10-25", "DPDC")
    assert out["confidence"] == 0.95


def test_misread_amount_is_repaired_from_the_bill_arithmetic_but_flagged() -> None:
    out = check_fields(bill(amount_bdt=2300.0), PrintedText((GOOD, GOOD)))
    assert out["amount_bdt"] == 2200.0
    assert out["confidence"] < 0.8


def test_late_payment_total_is_not_taken_as_the_bill_amount() -> None:
    out = check_fields(bill(amount_bdt=2310.0), PrintedText((GOOD, GOOD)))
    assert out["amount_bdt"] == 2200.0
    assert out["confidence"] < 0.8


def test_a_date_nobody_printed_is_dropped() -> None:
    two = GOOD + "\nIssued 01/10/2026"
    out = check_fields(bill(due_date="29/10/2023"), PrintedText((two, two)))
    assert out["due_date"] is None
    assert out["confidence"] < 0.8


def test_named_month_due_date_is_understood() -> None:
    due = bill_due_date({"due_date": "25 Oct 2026"})
    assert due and due.date().isoformat() == "2026-10-25"


@pytest.mark.skipif(not printed_text.available(), reason="tesserocr not installed")
def test_reads_bangla_numerals_from_a_tilted_photo() -> None:
    read = printed_text.read((IMAGES / "live_user_17.jpg").read_bytes())
    assert read
    assert "2026-10-20" in read.dates()
    assert 680.0 in read.amounts()[0]


def test_unreadable_photo_is_a_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(printed_text, "read", lambda _: None)
    with pytest.raises(ocr.NotADocumentError, match="good light"):
        ocr.extract_via_tesseract(b"x", None)


def test_tesseract_route_keeps_the_photo_here_and_redacts_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[str] = []

    class TextOnly:
        def chat(self, messages: list[dict[str, str]], schema: Any = None, **_: Any) -> Any:
            sent.append(messages[-1]["content"])
            if schema is ocr.DocumentKind:
                return {"document_type": "utility_bill"}
            return bill()

    monkeypatch.setattr(ocr, "get_llm_client", TextOnly)
    monkeypatch.setattr(
        printed_text, "read", lambda _: PrintedText((GOOD + "\nMobile 01711223344",) * 2)
    )
    kind, fields = ocr.extract_via_tesseract(b"photo", None)
    assert (kind, fields["amount_bdt"]) == ("utility_bill", 2200.0)
    assert len(sent) == 2
    assert all("01711223344" not in s for s in sent)


def test_deepseek_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.llm.client import DeepSeekClient, OllamaClient, estimate_cost_usd

    client = DeepSeekClient(api_key="k")
    assert client.chat_model == "deepseek-flash"  # deepseek-chat was shut off on 2026-07-24
    assert client.request_options == {"thinking": {"type": "disabled"}}
    assert OllamaClient().request_options == {}
    assert estimate_cost_usd("gemma3:12b", 1000, 0, 1000) == 0

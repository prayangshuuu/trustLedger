"""Digits from bill photos, read by Tesseract and checked against each other.

The vision model understands a bill (what it is, whether it is stamped paid) but misreads Bangla
numerals. Tesseract reads printed numerals well but understands nothing. So the numbers come from
two Tesseract readings, and a total that nothing confirms is sent to the borrower for checking.
"""

import io
import logging
import re
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps

from app.parsers.sms import find_date, normalize_bangla_digits

logger = logging.getLogger("trustledger.ocr")

TESSDATA = Path(__file__).resolve().parents[3] / "models" / "tessdata"
READERS = ("ben_best+eng", "ben+eng")
MIN_TEXT_CONFIDENCE = 60
# names as printed on bills; one unambiguous hit beats the vision model's guess
PROVIDERS = {
    "DESCO": ("desco", "ডেসকো"),
    "DPDC": ("dpdc", "ডিপিডিসি"),
    "NESCO": ("nesco", "নেসকো"),
    "BREB": ("breb", "পল্লী বিদ্যুতায়ন", "পল্লী বিদ্যুতায়ন", "পল্লী বিদ্যুৎ"),
    "Titas": ("titas", "তিতাস"),
    "WASA": ("wasa", "ওয়াসা", "ওয়াসা"),
}
AMOUNT_RE = re.compile(r"(?<![\d/.,-])\d[\d,]*[.,]\d{2}(?![\d/])")
DATE_RE = re.compile(r"\d{1,4}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+[^\W\d]+\s+\d{4}")


@dataclass(frozen=True)
class PrintedText:
    readings: tuple[str, ...]  # best reader first, Bangla digits already converted

    @property
    def text(self) -> str:
        return self.readings[0]

    def amounts(self) -> list[set[float]]:
        return [
            {float(re.sub(r"[.,]", "", m)) / 100 for m in AMOUNT_RE.findall(r)}
            for r in self.readings
        ]

    def dates(self) -> set[str]:
        found = (find_date(m) for r in self.readings for m in DATE_RE.findall(r))
        return {d.date().isoformat() for d in found if d}


@lru_cache(maxsize=1)
def available() -> bool:
    try:
        import tesserocr  # noqa: F401
    except ImportError:
        return False
    return all((TESSDATA / f"{x}.traineddata").exists() for x in ("ben_best", "ben", "eng"))


@contextmanager
def _reader(lang: str) -> Iterator[Any]:
    from tesserocr import PSM, PyTessBaseAPI

    with PyTessBaseAPI(path=str(TESSDATA), lang=lang, psm=PSM.AUTO) as api:
        yield api


def _straighten(gray: Image.Image) -> Image.Image:
    """Undo a small camera tilt: text rows are sharpest when they are level."""
    small = gray.copy()
    small.thumbnail((600, 600))

    def sharpness(angle: float) -> float:
        rows = np.asarray(small.rotate(angle, fillcolor=128), dtype=float).mean(axis=1)
        return float(np.var(np.diff(rows)))

    angle = max((a / 2 for a in range(-12, 13)), key=sharpness)
    return gray.rotate(angle, fillcolor=128, resample=Image.Resampling.BICUBIC)


def read(image_bytes: bytes) -> PrintedText | None:
    """Text of a photo, or None when Tesseract is missing or cannot read it (handwriting, blur)."""
    if not available():
        return None
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            gray = _straighten(ImageOps.autocontrast(img.convert("L")))
        scale = min(2.0, 2400 / max(gray.size))
        if scale > 1:
            size = (int(gray.width * scale), int(gray.height * scale))
            gray = gray.resize(size, Image.Resampling.LANCZOS)
        texts = []
        for lang in READERS:
            with _reader(lang) as api:
                api.SetImage(gray)
                text = normalize_bangla_digits(api.GetUTF8Text())
                if api.MeanTextConf() >= MIN_TEXT_CONFIDENCE and len(text.strip()) > 20:
                    texts.append(re.sub(r"\n\s*\n+", "\n", text).strip()[:3000])
        return PrintedText(tuple(texts)) if texts else None
    except Exception as e:  # noqa: BLE001 - the vision model still has the photo
        logger.warning("Tesseract could not read the photo (%s)", type(e).__name__)
        return None


def _is_sum(total: float, amounts: set[float]) -> bool:
    """Net bill + VAT (at most a quarter of it) = total."""
    return any(
        0 < vat <= net / 4 and abs(net + vat - total) < 0.01
        for net in amounts
        for vat in amounts
        if net != total and vat != total
    )


def check_fields(fields: dict[str, Any], printed: PrintedText) -> dict[str, Any]:
    """Settle amount, due date and provider against the printed text.

    Lowers the confidence below the review limit whenever the number is not confirmed.
    """
    out = dict(fields)
    readings = printed.amounts()
    everything = set().union(*readings)
    amount = float(out.get("amount_bdt") or 0)
    # net + VAT = total; a late-payment total is also such a sum, so the smallest is due on time
    sums = [a for a in everything if any(_is_sum(a, r) for r in readings)]
    late_total = bool(sums) and min(sums) < amount <= min(sums) * 1.25
    agreed = len(readings) > 1 and all(amount in r for r in readings)
    if late_total or not (agreed or amount in sums):
        if sums:
            out["amount_bdt"] = min(sums)
        out["confidence"] = min(float(out.get("confidence") or 0.9), 0.6)

    if out.get("document_type") == "utility_bill":
        dates = printed.dates()
        due = find_date(normalize_bangla_digits(str(out.get("due_date") or "")))
        if due and due.date().isoformat() in dates:
            out["due_date"] = due.date().isoformat()
        else:
            # never keep a date nobody printed: a wrong due day turns late bills into on-time ones
            out["due_date"] = next(iter(dates)) if len(dates) == 1 else None
            if out["due_date"] is None:
                out["confidence"] = min(float(out.get("confidence") or 0.9), 0.6)
        lowered = " ".join(printed.readings).lower()
        named = [p for p, names in PROVIDERS.items() if any(n in lowered for n in names)]
        if len(named) == 1:
            out["provider"] = named[0]
    return out


def check_khata(fields: dict[str, Any], printed: PrintedText | None) -> dict[str, Any]:
    """Keep every khata page below the review limit until the borrower has checked it.

    In our tests local vision models got most Bangla khata amounts wrong, so the reading only
    pre-fills the page. Dates that Tesseract did not see are dropped instead of guessed.
    """
    out = dict(fields)
    dates = printed.dates() if printed else set()
    entries = []
    for entry in out.get("entries") or []:
        found = find_date(normalize_bangla_digits(str(entry.get("date") or "")))
        day = found.date().isoformat() if found else None
        entries.append({**entry, "date": day if day in dates else None})
    out["entries"] = entries
    out["confidence"] = min(float(out.get("confidence") or 0.9), 0.5)
    return out

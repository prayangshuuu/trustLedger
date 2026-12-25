"""Reads ruled khata pages cell by cell: which column a number is in, and what it says.

Vision models misread Bangla digits and mix up the credit and payment columns. Here the ruled
lines give the columns, Tesseract reads the printed headings, and a small network trained on
handwritten and printed Bangla digits (backend/scripts/train_bangla_digits.py) reads the numbers.
Pages without ruled columns return None and the vision model's reading is used instead.
"""

import io
import itertools
import logging
import re
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

from app.parsers import printed_text
from app.parsers.sms import find_date

logger = logging.getLogger("trustledger.ocr")

WEIGHTS = Path(__file__).resolve().parents[3] / "models" / "bangla_digits.npz"
SIZE = 28
SEPARATOR = 10  # the slash in 05/10/2026 and in 500/-
WIDTH = 1600
INK_HEIGHT = 0.15  # of the row; anything smaller is dust or paper grain
TOTAL_RE = re.compile(r"মোট|সর্বমোট|\btotal\b", re.IGNORECASE)
HEADINGS = {
    "out": ("বাকি", "বাকী", "দিলাম", "ধার", "credit", "due"),
    "in": ("জমা", "পেলাম", "আদায়", "আদায়", "পরিশোধ", "paid", "received"),
    "date": ("তারিখ", "date"),
    "name": ("নাম", "ক্রেতা", "name", "customer"),
}


@lru_cache(maxsize=1)
def _weights() -> list[np.ndarray] | None:
    if not WEIGHTS.exists():
        return None
    with np.load(WEIGHTS) as z:
        return [z[k].astype(np.float32) for k in ("w0", "b0", "w1", "b1")]


def glyph(ink: np.ndarray) -> np.ndarray:
    """Centre a digit's ink (True = pen) in a SIZE x SIZE square, keeping its shape."""
    rows, cols = np.where(ink)
    crop = ink[rows.min() : rows.max() + 1, cols.min() : cols.max() + 1]
    image = Image.fromarray((crop * 255).astype(np.uint8))
    image.thumbnail((SIZE - 6, SIZE - 6), Image.Resampling.BOX)
    if max(image.size) < SIZE - 6:
        k = (SIZE - 6) / max(image.size)
        size = (max(1, round(image.width * k)), max(1, round(image.height * k)))
        image = image.resize(size, Image.Resampling.BILINEAR)
    out = np.zeros((SIZE, SIZE), np.float32)
    top, left = (SIZE - image.height) // 2, (SIZE - image.width) // 2
    out[top : top + image.height, left : left + image.width] = np.asarray(image) / 255
    peak = out.max()
    return out / peak if peak else out


def features(glyphs: np.ndarray) -> np.ndarray:
    """Pixels plus how much stroke runs in each of 8 directions, per 4x4 patch."""
    soft = ndimage.gaussian_filter(glyphs, (0, 0.8, 0.8))
    dy, dx = np.gradient(soft, axis=(1, 2))
    size = np.hypot(dx, dy)
    turn = (np.arctan2(dy, dx) / (2 * np.pi) * 8) % 8
    n, cells = len(glyphs), SIZE // 4
    maps = []
    for k in range(8):
        near = np.maximum(0, 1 - np.minimum(np.abs(turn - k), 8 - np.abs(turn - k)))
        maps.append((size * near).reshape(n, cells, 4, cells, 4).sum(axis=(2, 4)))
    hog = np.stack(maps, axis=1).reshape(n, -1)
    hog /= np.linalg.norm(hog, axis=1, keepdims=True) + 1e-6
    small = glyphs.reshape(n, SIZE // 2, 2, SIZE // 2, 2).mean(axis=(2, 4)).reshape(n, -1)
    return np.concatenate([hog * 6, small], axis=1).astype(np.float32)


def classify(glyphs: np.ndarray) -> np.ndarray:
    """Class probabilities (0-9, separator) for each glyph."""
    weights = _weights()
    assert weights is not None
    w0, b0, w1, b1 = weights
    logits = np.maximum(features(glyphs) @ w0 + b0, 0) @ w1 + b1
    e = np.exp(logits - logits.max(axis=1, keepdims=True))
    return np.asarray(e / e.sum(axis=1, keepdims=True))


def read_number(ink: np.ndarray) -> tuple[str, float]:
    """Digits, '/' and '.' in a cell, left to right, with the least certain digit's probability."""
    labels, n = ndimage.label(ink, structure=np.ones((3, 3)))
    if not n:
        return "", 0.0
    height = ink.shape[0]
    boxes = [
        (s[1].start, s[1].stop, s[0].start, s[0].stop, {i + 1})
        for i, s in enumerate(ndimage.find_objects(labels))
        if max(s[0].stop - s[0].start, s[1].stop - s[1].start) > max(4, height * 0.045)
    ]
    boxes.sort(key=lambda b: b[0])
    merged: list[tuple[int, int, int, int, set[int]]] = []
    for b in boxes:  # broken strokes of one digit sit above each other
        if merged:
            a = merged[-1]
            overlap = min(a[1], b[1]) - max(a[0], b[0])
            if overlap > 0.6 * min(a[1] - a[0], b[1] - b[0]):
                merged[-1] = (
                    min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3]), a[4] | b[4],
                )  # fmt: skip
                continue
        merged.append(b)
    if not merged:
        return "", 0.0
    tallest = max(b[3] - b[2] for b in merged)
    if tallest < INK_HEIGHT * height:
        return "", 0.0
    base = max(b[3] for b in merged if b[3] - b[2] >= 0.6 * tallest)
    glyphs, dashes = [], []
    for left, right, top, bottom, ids in merged:
        part = np.isin(labels[top:bottom, left:right], list(ids))
        flat = bottom - top < 0.3 * tallest
        dashes.append(flat)  # a dash separates, a dot or comma is nothing
        glyphs.append(glyph(part))
    p = classify(np.array(glyphs))
    text, sure = "", 1.0
    for probs, flat, box in zip(p, dashes, merged, strict=True):
        left, right, top, bottom, ids = box
        if flat:
            solid = min(right - left, bottom - top) > 0.09 * tallest and len(ids) == 1
            low = solid and (top + bottom) / 2 > base - 0.25 * tallest
            text += "/" if right - left > 0.3 * tallest else "." if low else ""
            continue
        digit, certainty = _label(probs)
        if right - left > 1.15 * (bottom - top) and right - left > 0.9 * tallest:
            whole = np.isin(labels[top:bottom, left:right], list(ids))
            digit, certainty = max(((digit, certainty), *_splits(whole)), key=lambda x: x[1])
        sure = min(sure, certainty)
        text += digit
    return text, sure


def to_amount(text: str) -> float:
    """ "1.200" and "1200/-" are 1200; only a dot before the last two digits is a decimal point."""
    text = text.split("/")[0].strip(".")
    whole, dot, tail = text.rpartition(".")
    if dot and len(tail) == 2 and whole:
        return float(f"{whole.replace('.', '')}.{tail}")
    digits = text.replace(".", "")
    return float(digits) if digits else 0.0


def _written(cell: np.ndarray) -> bool:
    labels, _ = ndimage.label(cell, structure=np.ones((3, 3)))
    found = ndimage.find_objects(labels)
    return any(s[0].stop - s[0].start >= INK_HEIGHT * cell.shape[0] for s in found)


def _label(probs: np.ndarray) -> tuple[str, float]:
    k = int(probs.argmax())
    return "/" if k == SEPARATOR else str(k), float(probs[k])


def _splits(ink: np.ndarray) -> list[tuple[str, float]]:
    """Ways to cut digits that touch, each at the thinnest place near an even split."""
    h, w = ink.shape
    out = []
    for n in (2, 3, 4):
        if w / n < 0.35 * h:
            break
        reach, column = max(2, w // (4 * n)), ink.sum(axis=0)
        cuts = [0]
        for i in range(1, n):
            low = max(cuts[-1] + 3, i * w // n - reach)
            cuts.append(low + int(column[low : i * w // n + reach].argmin()))
        cuts.append(w)
        pieces = [ink[:, a:b] for a, b in itertools.pairwise(cuts)]
        if all(piece.any() for piece in pieces):
            read = [_label(q) for q in classify(np.array([glyph(piece) for piece in pieces]))]
            out.append(("".join(t for t, _ in read), min(c for _, c in read)))
    return out


def _groups(mask: np.ndarray) -> list[int]:
    labels, n = ndimage.label(mask)
    return [int(c[0]) for c in ndimage.center_of_mass(mask, labels, range(1, n + 1))]


def _cells(ink: np.ndarray) -> tuple[list[int], list[int], np.ndarray] | None:
    """Row and column lines of the ruled table, and the ink with those lines removed."""
    h, w = ink.shape
    thick = ndimage.binary_dilation(ink, np.ones((3, 3)))
    across = ndimage.binary_opening(thick, np.ones((1, w // 12)))
    down = ndimage.binary_opening(thick, np.ones((h // 14, 1)))
    rows = _groups(
        ndimage.binary_dilation(across.any(axis=0)[None] & across, np.ones((5, 1))).mean(1) > 0.3
    )
    if len(rows) < 3:
        return None
    inside = down[rows[0] : rows[-1]]
    cols = _groups(ndimage.binary_dilation(inside, np.ones((1, 5))).mean(0) > 0.3)
    if len(cols) < 3:
        return None
    lines = ndimage.binary_dilation(across | down, np.ones((3, 3)))
    return rows, cols, ink & ~lines


def _heading(text: str) -> str | None:
    lowered = text.lower()
    return next((k for k, words in HEADINGS.items() if any(w in lowered for w in words)), None)


def read_page(image_bytes: bytes) -> list[dict[str, Any]] | None:
    """Khata lines as {customer_name, amount_bdt, direction, date, sure}, or None if not ruled."""
    if _weights() is None or not printed_text.available():
        return None
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            gray = printed_text._straighten(ImageOps.autocontrast(img.convert("L")))
        gray = gray.resize(
            (WIDTH, round(gray.height * WIDTH / gray.width)), Image.Resampling.LANCZOS
        )
        page = np.asarray(gray, np.float32)
        local = ndimage.uniform_filter(page, 61)
        grid = _cells(page < local - 18)
        if grid is None:
            return None
        rows, cols, ink = grid
        spans = [(a, b) for a, b in itertools.pairwise(cols) if b - a > 40]

        with printed_text._reader("ben+eng") as api:
            api.SetPageSegMode(7)  # one line per cell

            def text(top: int, bottom: int, left: int, right: int) -> str:
                if bottom - top < 25 or not _written(
                    ink[top + 5 : bottom - 5, left + 6 : right - 6]
                ):
                    return ""
                api.SetImage(gray.crop((left + 6, top + 5, right - 6, bottom - 5)))
                found = str(api.GetUTF8Text()).strip()
                if not found:  # short words sometimes need a larger picture
                    crop = gray.crop((left + 6, top + 5, right - 6, bottom - 5))
                    api.SetImage(crop.resize((crop.width * 2, crop.height * 2)))
                    found = str(api.GetUTF8Text()).strip()
                return found

            for r, (top, bottom) in enumerate(itertools.pairwise(rows)):
                kinds = [_heading(text(top, bottom, a, b)) for a, b in spans]
                if "in" in kinds or "out" in kinds:
                    break
                if r == 2:
                    return None
            else:
                return None

            # a column with an unread heading may hold payments: work it out or give up, never skip it
            unread = [
                i
                for i, (left, right) in enumerate(spans)
                if kinds[i] is None and _written(ink[top + 5 : bottom - 5, left + 6 : right - 6])
            ]
            if unread:
                missing = [k for k in ("in", "out") if k not in kinds]
                if len(unread) > 1 or len(missing) != 1:
                    return None
                kinds[unread[0]] = missing[0]

            entries = []
            for top, bottom in itertools.pairwise(rows[r + 1 :]):
                if bottom - top < 25:
                    continue
                name, day, found = "", None, []
                for (left, right), kind in zip(spans, kinds, strict=True):
                    cell = ink[top + 4 : bottom - 4, left + 6 : right - 6]
                    if kind == "name":
                        name = text(top, bottom, left, right)
                    elif kind == "date":
                        digits, sure = read_number(cell)
                        parts = [p for p in digits.replace(".", "").split("/") if p]
                        when = find_date("/".join(parts)) if len(parts) == 3 else None
                        now = datetime.now(UTC)
                        recent = when and now - timedelta(days=3 * 365) < when <= now
                        # a wrong month skews the average more than a missing date
                        day = when.date().isoformat() if when and recent and sure > 0.97 else None
                    elif kind in ("in", "out"):
                        digits, sure = read_number(cell)
                        amount = to_amount(digits)
                        if 0 < amount < 10_000_000:
                            found.append((kind, amount, sure))
                if TOTAL_RE.search(name):
                    continue
                for kind, amount, sure in found:
                    entries.append(
                        {
                            "customer_name": name,
                            "amount_bdt": amount,
                            "direction": kind,
                            "date": day,
                            "sure": round(sure, 3),
                        }
                    )
        return entries or None
    except Exception as e:  # noqa: BLE001 - the vision model still has the photo
        logger.warning("Khata table could not be read (%s)", type(e).__name__)
        return None

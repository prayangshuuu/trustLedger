"""Khata pages whose numbers are real handwriting, for testing the reader.

Digits come from the CMATERdb test split (free for non-commercial use), which the reader is never
trained on. Every digit is by a random writer, which is harder than one shopkeeper's page. Names
and headings are printed.

    uv run python evals/khata/handwriting.py <folder with testing.npz> <folder with word images>
"""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
WORDS = ("name", "date", "out", "in", "রহিম", "করিম", "সালমা", "জসিম")
PAGES = 8
COLUMNS = (40, 260, 560, 760, 960)


def main(digits: Path, words: Path) -> None:
    rng = np.random.default_rng(7)
    with np.load(digits / "testing.npz") as z:
        images = z["images"].reshape(len(z["images"]), 32, 32, -1).mean(axis=3)
        labels = z["labels"].astype(int)
    word = {w: Image.open(words / f"w{i}.png").convert("L") for i, w in enumerate(WORDS)}

    def put(page: Image.Image, x: int, y: int, w: str) -> None:
        page.paste(40, (x, y), word[w].point(lambda v: 255 - v))

    def write(page: Image.Image, x: int, y: int, text: str, size: int) -> None:
        for c in text:
            if c == "/":
                ImageDraw.Draw(page).line((x + 12, y - 1, x + 3, y + size), 40, 3)
                x += 17
                continue
            g = images[rng.choice(np.where(labels == int(c))[0])]
            paper = np.median(np.r_[g[0], g[-1], g[:, 0], g[:, -1]])
            ink = np.abs(g - paper)
            k = int(size * rng.uniform(0.9, 1.15))
            mask = Image.fromarray((ink / ink.max() * 215).astype("uint8")).resize((k, k), 3)
            page.paste(40, (x, y + int(rng.integers(-3, 4))), mask)
            x += k - 4 + int(rng.integers(0, 9))

    truth: dict[str, Any] = json.loads((HERE / "labels.json").read_text())
    truth = {k: v for k, v in truth.items() if k.startswith("printed")}
    for n in range(PAGES):
        page = Image.new("L", (1000, 900), 232)
        draw = ImageDraw.Draw(page)
        order = ("in", "out") if n % 2 else ("out", "in")
        rows = int(rng.integers(5, 10))
        lines = [60 + 70 * i for i in range(rows + 2)]
        for y in lines:
            draw.line((COLUMNS[0], y, COLUMNS[-1], y), 150, 2)
        for x in COLUMNS:
            draw.line((x, lines[0], x, lines[-1]), 150, 2)
        for x, heading in zip(COLUMNS, ("name", "date", *order), strict=False):
            put(page, x + 20, lines[0] + 12, heading)
        entries = []
        for r in range(rows):
            y = lines[r + 1] + 17
            small = rng.random() < 0.5
            amount = int(rng.integers(20, 1000) if small else rng.integers(1000, 9999))
            side = str(rng.choice(["in", "out"]))
            day, month = int(rng.integers(1, 29)), int(rng.integers(1, 12))
            put(page, COLUMNS[0] + 14, y - 5, WORDS[4 + r % 4])
            write(page, COLUMNS[1] + 12, y, f"{day:02d}/{month:02d}/2026", 28)
            write(page, COLUMNS[2 + order.index(side)] + 20, y, str(amount), 34)
            entries.append([amount, side, f"2026-{month:02d}-{day:02d}"])
        photo = page.rotate(rng.uniform(-2, 2), fillcolor=215, resample=3, expand=True)
        a = np.asarray(photo.filter(ImageFilter.GaussianBlur(0.8)), float)
        a = a * np.linspace(1, 0.75, a.shape[1]) + rng.normal(0, 5, a.shape)
        name = f"handwritten_{n}.jpg"
        Image.fromarray(a.clip(0, 255).astype("uint8")).save(HERE / "images" / name, quality=80)
        truth[name] = entries
    (HERE / "labels.json").write_text(json.dumps(truth, indent=1) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))

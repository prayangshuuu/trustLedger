"""Train the Bangla digit reader used on khata pages (models/bangla_digits.npz).

Handwriting comes from CMATERdb 3.1.1 (Jadavpur University), which is free for NON-COMMERCIAL use:
retrain on digits you have rights to before a commercial launch. Printed digits are drawn from
whatever Bangla fonts this machine has.

    uv run python backend/scripts/train_bangla_digits.py <folder with training.npz and testing.npz>

The files are at github.com/prabhuomkar/CMATERdb (datasets/bangla-numerals).
"""

import glob
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from sklearn.neural_network import MLPClassifier

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.parsers.khata_grid import SEPARATOR, WEIGHTS, classify, features, glyph

COPIES = 16
FONTS = [
    f
    for pattern in ("/System/Library/Fonts/*angla*", "/System/Library/Fonts/Supplemental/*angla*",
                    "/usr/share/fonts/**/*engali*")
    for f in glob.glob(pattern, recursive=True)
]  # fmt: skip


def load(path: Path) -> tuple[np.ndarray, np.ndarray]:
    with np.load(path) as z:
        images, labels = z["images"], z["labels"]
    gray = images.reshape(len(images), 32, 32, -1).mean(axis=3)
    paper = np.median(gray[:, 0], axis=1)[:, None, None]
    return np.abs(gray - paper) > 90, labels.astype(int)


def distort(ink: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    big = np.kron(np.pad(ink, 4), np.ones((3, 3)))
    a, shear, sx, sy = rng.normal(0, 0.12), rng.normal(0, 0.15), *rng.uniform(0.8, 1.2, 2)
    m = np.array([[np.cos(a) * sy, -np.sin(a)], [np.sin(a) + shear, np.cos(a) * sx]])
    middle = np.array(big.shape) / 2
    out = ndimage.affine_transform(big, m, middle - m @ middle, order=1) > 0.5
    width = rng.integers(-1, 3)
    if width > 0:
        out = ndimage.binary_dilation(out, iterations=int(width))
    elif width < 0 and ndimage.binary_erosion(out).sum() > 40:
        out = ndimage.binary_erosion(out)
    return out if out.sum() > 20 else big > 0.5


def printed() -> tuple[list[np.ndarray], list[int]]:
    images, labels = [], []
    for path in FONTS:
        for index in range(4):
            try:
                font = ImageFont.truetype(path, 30, index=index)
            except OSError:
                break
            for d in range(10):
                im = Image.new("L", (48, 60))
                ImageDraw.Draw(im).text((8, 6), chr(0x09E6 + d), 255, font=font)
                ink = np.asarray(im) > 128
                if ink.sum() > 20:
                    images.append(ink)
                    labels.append(d)
    return images, labels


def slashes(n: int, rng: np.random.Generator) -> list[np.ndarray]:
    out = []
    for _ in range(n):
        im = Image.new("L", (48, 60))
        x, lean = 24, rng.uniform(1, 13)
        ends = ((x + lean, rng.uniform(4, 10)), (x - lean, rng.uniform(48, 56)))
        ImageDraw.Draw(im).line(ends, 255, int(rng.integers(3, 8)))
        out.append(np.asarray(im) > 128)
    return out


def main(folder: Path) -> None:
    rng = np.random.default_rng(42)
    hand, hand_y = load(folder / "training.npz")
    fonts, fonts_y = printed()
    X = [glyph(ink) for ink in hand] + [glyph(ink) for ink in fonts]
    y = [*hand_y, *fonts_y]
    for _ in range(COPIES):
        X += [glyph(distort(ink, rng)) for ink in hand]
        y += list(hand_y)
    for _ in range(COPIES * 4):
        X += [glyph(distort(ink, rng)) for ink in fonts]
        y += fonts_y
    X += [glyph(s) for s in slashes(3000, rng)]
    y += [SEPARATOR] * 3000
    net = MLPClassifier((192,), alpha=3e-3, batch_size=256, max_iter=14, random_state=42)
    net.fit(features(np.array(X)), y)
    np.savez_compressed(
        WEIGHTS,
        w0=net.coefs_[0].astype(np.float16), b0=net.intercepts_[0].astype(np.float16),
        w1=net.coefs_[1].astype(np.float16), b1=net.intercepts_[1].astype(np.float16),
    )  # fmt: skip
    test, test_y = load(folder / "testing.npz")
    predicted = classify(np.array([glyph(t) for t in test])).argmax(axis=1)
    print(
        f"fonts {len(fonts) // 10}, held-out handwritten digits: {(predicted == test_y).mean():.3f}"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))

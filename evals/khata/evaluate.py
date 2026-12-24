"""Accuracy of the ruled-khata reader. Runs offline, no language model needed.

uv run python evals/khata/evaluate.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend"))


def run_evaluation() -> dict[str, dict[str, float]]:
    from app.parsers.khata_grid import read_page

    out: dict[str, dict[str, float]] = {}
    for kind in ("printed", "handwritten"):
        lines = amount = side = dated = date_right = 0
        for name, truth in json.loads((HERE / "labels.json").read_text()).items():
            if not name.startswith(kind):
                continue
            lines += len(truth)
            read = read_page((HERE / "images" / name).read_bytes()) or []
            if len(read) != len(truth):
                continue  # lines cannot be matched up, so all of them count as wrong
            for (value, direction, day), entry in zip(truth, read, strict=True):
                amount += entry["amount_bdt"] == value
                side += entry["direction"] == direction
                dated += entry["date"] is not None
                date_right += entry["date"] == day
        out[kind] = {
            "lines": lines,
            "amount_accuracy": round(amount / lines, 4),
            "column_accuracy": round(side / lines, 4),
            "dates_read": round(dated / lines, 4),
            "dates_correct_when_read": round(date_right / dated, 4) if dated else 0.0,
        }
    return out


if __name__ == "__main__":
    print(json.dumps(run_evaluation(), indent=2))

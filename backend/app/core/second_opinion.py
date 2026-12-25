"""The federated model scores each applicant beside the main model.

It was trained without pooling borrower data and is differentially private. It never changes a
score; when the two models clearly disagree, the application goes to a human reviewer.
"""

import json
import logging
import math
from functools import lru_cache
from typing import Any

from app.core.model import get_model_dir

logger = logging.getLogger("trustledger.model")

CLEAR_MARGIN = 0.05
DISAGREE_FLAG = "models_disagree"


@lru_cache(maxsize=1)
def _load() -> dict[str, Any] | None:
    path = get_model_dir() / "flower_meta.json"
    if not path.exists():
        logger.warning("No federated model at %s; second opinion is off", path)
        return None
    meta: dict[str, Any] = json.loads(path.read_text())
    return meta


def second_opinion(features: dict[str, Any], p_main: float) -> dict[str, Any] | None:
    """Federated probability and whether it clearly contradicts the main model."""
    meta = _load()
    if meta is None:
        return None
    scaled, missing = [], []
    for name, center, scale in zip(meta["features"], meta["center"], meta["scale"], strict=True):
        raw = features.get(name)
        value = math.nan if raw is None else float(raw)
        gone = math.isnan(value)
        scaled.append(0.0 if gone else max(-4.0, min(4.0, (value - center) / scale)))
        missing.append(float(gone))
    *weights, bias = meta["weights"]
    p = 1 / (
        1 + math.exp(-(sum(w * x for w, x in zip(weights, scaled + missing, strict=True)) + bias))
    )
    main, other = p_main - meta["main_threshold"], p - meta["threshold"]
    return {
        "p_repay": round(p, 4),
        "agrees": (main >= 0) == (other >= 0),
        "clear_disagreement": main * other < 0 and min(abs(main), abs(other)) > CLEAR_MARGIN,
        "epsilon": meta["epsilon"],
    }

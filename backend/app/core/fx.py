"""Fixed exchange rates to taka."""

from functools import lru_cache
from pathlib import Path

import yaml


@lru_cache(maxsize=1)
def _rates() -> dict[str, float]:
    path = Path(__file__).resolve().parents[1] / "data" / "fx.yaml"
    return {"BDT": 1.0, **yaml.safe_load(path.read_text())}


def to_bdt(amount: float, currency: str) -> float:
    """Raises ValueError for a currency without a rate rather than guessing."""
    rate = _rates().get(currency.upper())
    if rate is None:
        raise ValueError(f"No exchange rate for {currency}")
    return round(amount * rate, 2)

"""Dataset loading and the notebook's split / preprocessing, partitioned by division."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "datasets" / "trustledger_synthetic_bd.csv"
SEED = 42
FEATURES = [
    "monthly_inflow_bdt", "income_volatility", "months_on_wallet", "txn_per_month", "bills_on_time",
    "recharge_regularity", "savings_ratio", "sends_money_home", "bhorsha_score", "loan_to_income",
]  # fmt: skip

# Fixed typical value and spread per feature, chosen from domain knowledge. Using the data's own
# mean and deviation would leak a little about every borrower outside the privacy budget.
CENTER = np.array([12000, 0.35, 24, 10, 0.75, 0.65, 0.06, 0.4, 50, 5.0])
SCALE = np.array([8000, 0.2, 15, 5, 0.2, 0.2, 0.05, 0.5, 15, 2.0])


def prepare(rows: pd.DataFrame) -> np.ndarray:
    """20 inputs: scaled features (missing = typical) followed by missing flags."""
    z = (rows[FEATURES].to_numpy(float) - CENTER) / SCALE
    missing = np.isnan(z)
    return np.asarray(np.c_[np.clip(np.where(missing, 0.0, z), -4, 4), missing.astype(float)])


def sig(z: np.ndarray) -> np.ndarray:
    return np.asarray(1.0 / (1.0 + np.exp(-z)))


@dataclass
class Partitioned:
    clients: dict[str, tuple[np.ndarray, np.ndarray]]  # division -> (X, y)
    X_test: np.ndarray
    y_test: np.ndarray
    n_features: int


def load_dataset(path: Path | None = None, fallback_rows: int = 20000) -> pd.DataFrame:
    """The notebook's synthetic CSV, or (when it is absent, e.g. in CI) the same generator."""
    path = path or DATA_PATH
    if path.exists():
        csv: pd.DataFrame = pd.read_csv(path)
        return csv
    import sys

    sys.path.insert(0, str(ROOT / "backend"))
    from app.demo_seed import generate_population

    rows = generate_population(fallback_rows, seed=SEED)
    df = pd.DataFrame(
        [
            {
                **r["features"],
                "division": r["division"],
                "group": f"{r['gender']}_{r['region']}",
                "has_bank_account": int(r["has_bank_account"]),
                "has_salary_slip": int(r["has_salary_slip"]),
                "repaid": int(r["repaid"]),
            }
            for r in rows
        ]
    )
    return df


def partition(df: pd.DataFrame) -> Partitioned:
    """Same split as the notebook (60/20/20 stratified, seed 42); train split by division."""
    tr, rest = train_test_split(df, test_size=0.4, stratify=df.repaid, random_state=SEED)
    _, te = train_test_split(rest, test_size=0.5, stratify=rest.repaid, random_state=SEED)

    clients = {
        str(div): (prepare(g), g.repaid.to_numpy().astype(float))
        for div, g in tr.groupby("division")
    }
    X_test = prepare(te)
    return Partitioned(clients, X_test, te.repaid.to_numpy().astype(float), X_test.shape[1])

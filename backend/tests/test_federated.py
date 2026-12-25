"""Flower federated simulation: runs, learns, and stays close to the notebook when data exists."""

import json
from pathlib import Path

import numpy as np
import pytest

from federated.client import local_step
from federated.data import DATA_PATH, load_dataset, partition
from federated.privacy import CLIP, EPSILON, epsilon_for, noise_for
from federated.simulate import run_simulation

ROOT = Path(__file__).resolve().parents[2]
METRICS = json.loads((ROOT / "training_files/metrics.json").read_text())


def test_partition_has_eight_division_clients() -> None:
    data = partition(load_dataset())
    assert len(data.clients) == 8
    assert data.n_features == 20


def test_simulation_learns_on_generated_data(tmp_path: Path) -> None:
    history = run_simulation(rounds=8, save=False, data_path=tmp_path / "missing.csv")
    assert len(history) == 8
    assert history[-1] > 0.65


@pytest.mark.skipif(not DATA_PATH.exists(), reason="synthetic dataset not present (CI)")
def test_simulation_matches_notebook_federated_auc() -> None:
    history = run_simulation(rounds=40, save=False)
    assert abs(history[-1] - METRICS["trustledger"]["federated_auc"]) <= 0.02


def test_privacy_budget_is_real() -> None:
    """The old settings (noise 0.08, 40 rounds) spent an epsilon in the thousands."""
    assert epsilon_for(0.08, 40) > 1000
    noise = noise_for(EPSILON, 120)
    assert epsilon_for(noise, 120) == pytest.approx(EPSILON)
    published = json.loads((ROOT / "models/flower_meta.json").read_text())
    assert published["epsilon"] <= 1.0001


def test_one_borrower_moves_the_gradient_by_at_most_the_clip() -> None:
    rng = np.random.default_rng(0)
    X, y = rng.normal(0, 50, (200, 20)), rng.integers(0, 2, 200).astype(float)
    X[0], y[0] = 1e6, 1.0  # extreme borrower
    w = np.zeros(21)
    # lr = n makes the step equal the summed gradient (no weight decay at w = 0)
    with_all = local_step(w, X, y, epochs=1, lr=200)
    without = local_step(w, X[1:], y[1:], epochs=1, lr=199)
    assert np.linalg.norm(with_all - without) <= CLIP + 1e-9

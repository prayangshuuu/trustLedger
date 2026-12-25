"""Federated simulation: 8 Flower clients (one per division) running DP-SGD + FedAvg, in one process.

Uses Flower's real Server and ClientManager; clients run in-process instead of
over gRPC (no Ray needed). Compares the final AUC with the notebook's federated AUC and the
central XGBoost AUC from training_files/metrics.json.

    uv run python -m federated.simulate [--rounds 40]
"""

import argparse
import json
from pathlib import Path

import numpy as np
from flwr.client import Client
from flwr.common import (
    DisconnectRes,
    EvaluateIns,
    EvaluateRes,
    FitIns,
    FitRes,
    GetParametersIns,
    GetParametersRes,
    GetPropertiesIns,
    GetPropertiesRes,
    ReconnectIns,
    parameters_to_ndarrays,
)
from flwr.server import Server, SimpleClientManager
from flwr.server.client_proxy import ClientProxy

from federated.client import EPOCHS, TrustLedgerClient
from federated.data import CENTER, FEATURES, SCALE, load_dataset, partition, sig
from federated.privacy import DELTA, EPSILON, epsilon_for, noise_for
from federated.server import build_strategy, central_evaluate

ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = ROOT / "training_files" / "metrics.json"


class InProcessClientProxy(ClientProxy):
    """ClientProxy that calls a Flower Client directly (stand-in for the gRPC connection)."""

    def __init__(self, cid: str, client: Client) -> None:
        super().__init__(cid)
        self.client = client

    def get_properties(
        self, ins: GetPropertiesIns, timeout: float | None, group_id: int | None
    ) -> GetPropertiesRes:
        return self.client.get_properties(ins)

    def get_parameters(
        self, ins: GetParametersIns, timeout: float | None, group_id: int | None
    ) -> GetParametersRes:
        return self.client.get_parameters(ins)

    def fit(self, ins: FitIns, timeout: float | None, group_id: int | None) -> FitRes:
        return self.client.fit(ins)

    def evaluate(
        self, ins: EvaluateIns, timeout: float | None, group_id: int | None
    ) -> EvaluateRes:
        return self.client.evaluate(ins)

    def reconnect(
        self, ins: ReconnectIns, timeout: float | None, group_id: int | None
    ) -> DisconnectRes:
        return DisconnectRes(reason="in-process")


def run_simulation(
    rounds: int = 40,
    save: bool = True,
    seed: int = 42,
    data_path: Path | None = None,
    epsilon: float = EPSILON,
) -> list[float]:
    """Run the federated simulation and return test AUC per round."""
    data = partition(load_dataset(data_path))
    history: list[float] = []
    noise = noise_for(epsilon, rounds * EPOCHS)
    strategy = build_strategy(
        data.n_features,
        len(data.clients),
        evaluate_fn=central_evaluate(data.X_test, data.y_test, history),
    )
    manager = SimpleClientManager()
    for i, (division, (X, y)) in enumerate(data.clients.items()):
        client = TrustLedgerClient(X, y, noise, seed=seed + i)
        manager.register(InProcessClientProxy(division, client.to_client()))
    server = Server(client_manager=manager, strategy=strategy)
    server.fit(num_rounds=rounds, timeout=None)
    weights = parameters_to_ndarrays(server.parameters)[0]

    if save:
        spent = epsilon_for(noise, rounds * EPOCHS)
        save_outputs(history, weights, sorted(data.clients), noise, spent)
        save_second_opinion(weights, data.X_test, spent)
    return history


def save_second_opinion(weights: np.ndarray, X_test: np.ndarray, epsilon: float) -> None:
    """What the API needs to run this model beside the main one (app/core/second_opinion.py)."""
    meta = json.loads((ROOT / "models" / "trustledger_meta.json").read_text())
    central = json.loads(METRICS_PATH.read_text())["trustledger"]["inclusion"]
    # Same approval rate as the main model, because the two probability scales differ slightly
    cut = np.quantile(sig(X_test @ weights[:-1] + weights[-1]), 1 - central["trustledger_approval"])
    out = {
        "features": FEATURES,
        "center": CENTER.tolist(),
        "scale": SCALE.tolist(),
        "weights": [round(float(x), 6) for x in weights],
        "threshold": round(float(cut), 4),
        "main_threshold": meta["threshold"],
        "epsilon": round(epsilon, 4),
        "delta": DELTA,
    }
    (ROOT / "models" / "flower_meta.json").write_text(json.dumps(out, indent=2) + "\n")


def save_outputs(
    history: list[float], weights: np.ndarray, clients: list[str], noise: float, epsilon: float
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    metrics = json.loads(METRICS_PATH.read_text())["trustledger"]
    np.save(ROOT / "models" / "flower_weights.npy", weights)
    plt.figure(figsize=(6, 3.5))
    plt.plot(
        range(1, len(history) + 1),
        history,
        label=f"Flower DP-FedAvg (8 divisions, ε = {epsilon:.1f})",
        color="#14B8A6",
    )
    plt.axhline(
        metrics["federated_auc"],
        ls=":",
        c="#F5B942",
        label=f"notebook FedAvg {metrics['federated_auc']:.4f}",
    )
    plt.axhline(metrics["auc"], ls="--", c="grey", label=f"central XGBoost {metrics['auc']:.4f}")
    plt.xlabel("round")
    plt.ylabel("test AUC")
    plt.title("Federated training with Flower")
    plt.legend(loc="lower right")
    plt.savefig(ROOT / "training_files" / "flower_federated.png", dpi=150, bbox_inches="tight")
    out = {
        "rounds": len(history),
        "clients": clients,
        "epsilon": round(epsilon, 4),
        "delta": DELTA,
        "noise_multiplier": round(noise, 2),
        "privacy_unit": "one borrower",
        "auc_per_round": [round(a, 4) for a in history],
        "final_auc": round(history[-1], 4),
        "notebook_federated_auc": metrics["federated_auc"],
        "central_xgboost_auc": metrics["auc"],
        "gap_vs_notebook": round(abs(history[-1] - metrics["federated_auc"]), 4),
    }
    (ROOT / "training_files" / "flower_metrics.json").write_text(json.dumps(out, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=40)
    args = parser.parse_args()
    history = run_simulation(args.rounds)
    metrics = json.loads(METRICS_PATH.read_text())["trustledger"]
    for i in (0, 4, 9, 19, len(history) - 1):
        if i < len(history):
            print(f"round {i + 1:>2}: AUC {history[i]:.4f}")
    print(
        f"final {history[-1]:.4f} | notebook federated {metrics['federated_auc']:.4f} "
        f"(gap {abs(history[-1] - metrics['federated_auc']):.4f}) | central XGBoost {metrics['auc']:.4f}"
    )


if __name__ == "__main__":
    main()

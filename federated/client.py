"""Flower client: trains the logistic scorer on data that never leaves the client.

Only the model weights (21 numbers) are sent back, and they are already differentially private:
every borrower's gradient is clipped and noised here, before the server sees anything.
"""

import numpy as np
from flwr.client import NumPyClient
from flwr.common import Config, Metrics
from sklearn.metrics import roc_auc_score

from federated.data import sig
from federated.privacy import CLIP, EPSILON, noise_for

EPOCHS = 3
LEARNING_RATE = 1.0


def local_step(
    w: np.ndarray,
    X: np.ndarray,
    y: np.ndarray,
    epochs: int = EPOCHS,
    lr: float = LEARNING_RATE,
    noise_multiplier: float = 0.0,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Full-batch gradient descent with per-borrower clipping and Gaussian noise (DP-SGD)."""
    rng = rng or np.random.default_rng()
    Z = np.c_[X, np.ones(len(y))]
    norms = np.linalg.norm(Z, axis=1)
    for _ in range(epochs):
        err = sig(Z @ w) - y
        clip = np.minimum(1.0, CLIP / (np.abs(err) * norms + 1e-12))
        grad = Z.T @ (err * clip) + rng.normal(0, noise_multiplier * CLIP, len(w))
        w = w - lr * (grad / len(y) + 1e-3 * np.r_[w[:-1], 0.0])
    return w


class TrustLedgerClient(NumPyClient):
    def __init__(
        self,
        X: np.ndarray,
        y: np.ndarray,
        noise_multiplier: float = 0.0,
        seed: int | None = None,
    ) -> None:
        """Leave seed unset outside simulations: anyone who knows it can subtract the noise."""
        self.X, self.y, self.noise_multiplier = X, y, noise_multiplier
        self.rng = np.random.default_rng(seed)

    def get_parameters(self, config: Config) -> list[np.ndarray]:
        return [np.zeros(self.X.shape[1] + 1)]

    def fit(
        self, parameters: list[np.ndarray], config: Config
    ) -> tuple[list[np.ndarray], int, Metrics]:
        w = local_step(
            parameters[0].copy(),
            self.X,
            self.y,
            noise_multiplier=self.noise_multiplier,
            rng=self.rng,
        )
        return [w], len(self.y), {}

    def evaluate(self, parameters: list[np.ndarray], config: Config) -> tuple[float, int, Metrics]:
        w = parameters[0]
        p = sig(self.X @ w[:-1] + w[-1])
        loss = float(-np.mean(self.y * np.log(p + 1e-9) + (1 - self.y) * np.log(1 - p + 1e-9)))
        auc = float(roc_auc_score(self.y, p)) if len(set(self.y)) > 1 else 0.5
        return loss, len(self.y), {"auc": auc}


def main() -> None:
    """Join a running Flower server with one division's local data (data never leaves)."""
    import argparse

    import flwr as fl

    from federated.data import load_dataset, partition

    parser = argparse.ArgumentParser()
    parser.add_argument("--division", default="Dhaka")
    parser.add_argument("--server", default="127.0.0.1:8080")
    parser.add_argument("--rounds", type=int, default=40, help="must match the server")
    parser.add_argument("--epsilon", type=float, default=EPSILON)
    args = parser.parse_args()
    X, y = partition(load_dataset()).clients[args.division]
    client = TrustLedgerClient(X, y, noise_for(args.epsilon, args.rounds * EPOCHS))
    fl.client.start_client(server_address=args.server, client=client.to_client())


if __name__ == "__main__":
    main()

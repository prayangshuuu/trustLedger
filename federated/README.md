# Federated learning (Flower)

The notebook's FedAvg simulation, rebuilt on Flower (`flwr`) with differential privacy.

| File | Role |
|---|---|
| `data.py` | Notebook split (60/20/20 stratified, seed 42) and preprocessing; train set partitioned by the 8 divisions |
| `client.py` | `TrustLedgerClient` (NumPyClient): 3 local steps of logistic regression, clipping and noising every borrower's gradient (DP-SGD); `python -m federated.client` joins a server over gRPC |
| `server.py` | plain FedAvg over weights that are already private; `python -m federated.server` |
| `privacy.py` | Converts between noise and the privacy budget (ε, δ) |
| `simulate.py` | 8 clients in one process using Flower's real `Server` + `ClientManager` (no Ray) |

```bash
uv run python -m federated.simulate            # 40 rounds, writes the plot + weights + metrics
# networked: one server, one client per division
uv run python -m federated.server --rounds 40 &
uv run python -m federated.client --division Dhaka &
...
```

Outputs: `training_files/flower_federated.png`, `training_files/flower_metrics.json`, `models/flower_weights.npy`, `models/flower_meta.json` (used by the API for the second opinion).

Result (40 rounds, ε = 1, δ = 1e-5): **AUC 0.759** vs notebook FedAvg **0.7574** and central XGBoost **0.7644**.

## What the privacy budget covers

- The unit is one borrower. ε = 1 limits how much the released weights can reveal about any one of them.
- Noise is added inside each division, before anything is sent, so the server does not have to be trusted.
- A division's own lender still sees its own borrowers' rows. The number of borrowers per division is treated as public.
- It assumes a borrower appears in one division only. Someone in two would spend up to twice the zCDP budget.
- Features are scaled with fixed constants (`CENTER`, `SCALE` in `data.py`), not statistics of the data, because those would leak outside the budget.
- Every retraining on the same borrowers spends more budget.
- The simulation uses fixed seeds so results repeat. Real clients must not: `client.py` leaves the seed unset.

The earlier version added noise on the server with multiplier 0.08. That is ε in the thousands, which protects nobody in practice.

## How it is used

The API scores each `/apply` application with this model too (`backend/app/core/second_opinion.py`). The central XGBoost model
still sets the score. If the two clearly disagree, a person reviews the case. On the held-out test set they reach the same
decision for 94% of applicants and clearly disagree for 0.3%.

## Not built

The clients are divisions (lenders or branches), not phones. Training on phones would need feature extraction on the phone,
which the app does not do yet. Secure aggregation (Flower SecAgg+) is not used either.

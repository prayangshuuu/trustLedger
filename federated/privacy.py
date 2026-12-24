"""Differential-privacy accounting for DP-SGD run inside each division.

Each borrower's gradient is clipped to CLIP and Gaussian noise is added before anything leaves the
division, so the guarantee covers one borrower and holds even if the server is curious. A borrower
is in one division only, and full-batch steps get no subsampling credit, which makes the bound
simple: k steps with noise multiplier z are (k / 2z^2)-zCDP (Bun and Steinke, 2016).
The number of borrowers per division is treated as public.
"""

import math

EPSILON = 1.0
DELTA = 1e-5  # below 1 / 60,000 training borrowers
CLIP = 1.0


def noise_for(epsilon: float, steps: int, delta: float = DELTA) -> float:
    """Smallest noise multiplier that keeps `steps` full-batch steps within epsilon."""
    log = math.log(1 / delta)
    rho = (math.sqrt(log + epsilon) - math.sqrt(log)) ** 2
    return math.sqrt(steps / (2 * rho))


def epsilon_for(noise_multiplier: float, steps: int, delta: float = DELTA) -> float:
    """Epsilon spent by `steps` steps at this noise multiplier."""
    if noise_multiplier <= 0:
        return math.inf
    rho = steps / (2 * noise_multiplier**2)
    return rho + 2 * math.sqrt(rho * math.log(1 / delta))

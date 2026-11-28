"""Statistical summaries shared by inference and experiment reports."""

from __future__ import annotations

import math


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval of a proportion, in percent."""
    if n == 0:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return round(100 * (mid - half) / d, 2), round(100 * (mid + half) / d, 2)


def mcnemar(fixed: int, broken: int) -> float:
    """Exact two-sided McNemar p-value, rounded as in the historical reports."""
    n = fixed + broken
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(fixed, broken) + 1)) / 2**n
    return round(min(1.0, 2 * tail), 4)

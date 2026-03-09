"""Statistical helpers for binary A/B test analysis."""

from __future__ import annotations

import math

from scipy.stats import norm


def normal_cdf(x: float) -> float:
    """Normal cumulative distribution function."""
    return float(norm.cdf(x))


def normal_ppf(q: float) -> float:
    """Normal inverse CDF (quantile function)."""
    return float(norm.ppf(q))


def two_proportion_ztest(
    count_a: int,
    n_a: int,
    count_b: int,
    n_b: int,
    alternative: str = "two-sided",
) -> tuple[float, float]:
    """Two-proportion z-test using pooled standard error.

    The test statistic is computed for (p_b - p_a), so positive z indicates B > A.
    """
    if n_a <= 0 or n_b <= 0:
        raise ValueError("n_a and n_b must be positive.")
    if count_a < 0 or count_b < 0:
        raise ValueError("Counts must be non-negative.")
    if count_a > n_a or count_b > n_b:
        raise ValueError("Counts cannot exceed sample sizes.")
    if alternative not in {"two-sided", "greater", "less"}:
        raise ValueError("alternative must be one of: two-sided, greater, less")

    p_a = count_a / n_a
    p_b = count_b / n_b

    p_pool = (count_a + count_b) / (n_a + n_b)
    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))

    if se == 0.0:
        return 0.0, 1.0

    z = (p_b - p_a) / se

    if alternative == "two-sided":
        p_value = 2.0 * (1.0 - normal_cdf(abs(z)))
    elif alternative == "greater":
        p_value = 1.0 - normal_cdf(z)
    else:
        p_value = normal_cdf(z)

    p_value = min(max(p_value, 0.0), 1.0)
    return float(z), float(p_value)


def diff_in_proportions_ci(
    p_a: float,
    n_a: int,
    p_b: float,
    n_b: int,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Wald confidence interval for (p_b - p_a)."""
    if not (0.0 <= p_a <= 1.0 and 0.0 <= p_b <= 1.0):
        raise ValueError("p_a and p_b must be between 0 and 1.")
    if n_a <= 0 or n_b <= 0:
        raise ValueError("n_a and n_b must be positive.")
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be between 0 and 1.")

    diff = p_b - p_a
    se = math.sqrt((p_a * (1.0 - p_a) / n_a) + (p_b * (1.0 - p_b) / n_b))

    if se == 0.0:
        return float(diff), float(diff)

    z = normal_ppf(1.0 - alpha / 2.0)
    lo = diff - z * se
    hi = diff + z * se
    return float(lo), float(hi)


def absolute_diff(p_a: float, p_b: float) -> float:
    """Absolute difference p_b - p_a."""
    return float(p_b - p_a)


def uplift(p_a: float, p_b: float) -> float:
    """Relative uplift (p_b - p_a) / p_a."""
    if p_a < 0.0 or p_b < 0.0:
        raise ValueError("p_a and p_b must be non-negative.")
    if p_a == 0.0:
        return math.inf if p_b > 0.0 else 0.0
    return float((p_b - p_a) / p_a)

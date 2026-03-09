"""Power, sample size, and MDE utilities for binary conversion metrics."""

from __future__ import annotations

from abtest.stats import normal_cdf, normal_ppf


def _validate_probability(name: str, value: float) -> None:
    if not (0.0 < value < 1.0):
        raise ValueError(f"{name} must be between 0 and 1 (exclusive).")


def _validate_positive(name: str, value: float) -> None:
    if value <= 0.0:
        raise ValueError(f"{name} must be positive.")


def _power_two_sided(p1: float, p2: float, n_control: float, ratio: float, alpha: float) -> float:
    n_treatment = n_control * ratio
    se = ((p1 * (1.0 - p1) / n_control) + (p2 * (1.0 - p2) / n_treatment)) ** 0.5
    if se == 0.0:
        return 0.0

    delta = abs(p2 - p1) / se
    z_alpha = normal_ppf(1.0 - alpha / 2.0)

    # Power for two-sided rejection region under N(delta, 1).
    power = (1.0 - normal_cdf(z_alpha - delta)) + normal_cdf(-z_alpha - delta)
    return float(min(max(power, 0.0), 1.0))


def sample_size_for_mde(
    baseline: float,
    mde_abs: float,
    alpha: float = 0.05,
    power: float = 0.8,
    ratio: float = 1.0,
) -> int:
    """Compute minimum control-group sample size needed for target power.

    When ratio=1.0, returned value is sample size per group.
    """
    _validate_probability("baseline", baseline)
    _validate_positive("mde_abs", mde_abs)
    _validate_probability("alpha", alpha)
    _validate_probability("power", power)
    _validate_positive("ratio", ratio)

    p2 = baseline + mde_abs
    if p2 >= 1.0:
        raise ValueError("baseline + mde_abs must be < 1.")

    low, high = 2, 2
    while _power_two_sided(baseline, p2, high, ratio, alpha) < power:
        high *= 2
        if high > 1_000_000_000:
            raise ValueError("Required sample size exceeds search limit.")

    while low < high:
        mid = (low + high) // 2
        achieved = _power_two_sided(baseline, p2, mid, ratio, alpha)
        if achieved >= power:
            high = mid
        else:
            low = mid + 1

    return int(low)


def power_for_sample_size(
    baseline: float,
    mde_abs: float,
    n_per_group: int,
    alpha: float = 0.05,
    ratio: float = 1.0,
) -> float:
    """Compute achieved power for a fixed control size and allocation ratio."""
    _validate_probability("baseline", baseline)
    _validate_positive("mde_abs", mde_abs)
    _validate_probability("alpha", alpha)
    _validate_positive("ratio", ratio)

    if n_per_group <= 1:
        raise ValueError("n_per_group must be greater than 1.")

    p2 = baseline + mde_abs
    if p2 >= 1.0:
        raise ValueError("baseline + mde_abs must be < 1.")

    return _power_two_sided(baseline, p2, float(n_per_group), ratio, alpha)


def mde_for_sample_size(
    baseline: float,
    n_per_group: int,
    alpha: float = 0.05,
    power: float = 0.8,
) -> float:
    """Compute detectable absolute MDE for fixed sample size and target power."""
    _validate_probability("baseline", baseline)
    _validate_probability("alpha", alpha)
    _validate_probability("power", power)

    if n_per_group <= 1:
        raise ValueError("n_per_group must be greater than 1.")

    lo = 1e-7
    hi = 1.0 - baseline - 1e-7
    if hi <= lo:
        raise ValueError("No feasible MDE range for the provided baseline.")

    max_power = power_for_sample_size(baseline, hi, n_per_group, alpha)
    if max_power < power:
        raise ValueError("Target power is unreachable with this sample size.")

    for _ in range(80):
        mid = (lo + hi) / 2.0
        achieved = power_for_sample_size(baseline, mid, n_per_group, alpha)
        if achieved >= power:
            hi = mid
        else:
            lo = mid

    return float(hi)

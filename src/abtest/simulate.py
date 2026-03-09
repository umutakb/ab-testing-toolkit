"""Synthetic data generators for demo A/B datasets."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

from abtest.io import write_csv


def generate_ab_binary(
    out_path: str | Path,
    seed: int,
    n_users: int = 20_000,
    baseline: float = 0.10,
    uplift_b: float = 0.015,
) -> pd.DataFrame:
    """Generate deterministic binary conversion A/B dataset."""
    if n_users <= 1:
        raise ValueError("n_users must be greater than 1.")
    if not (0.0 < baseline < 1.0):
        raise ValueError("baseline must be between 0 and 1.")
    if uplift_b <= 0.0:
        raise ValueError("uplift_b must be positive.")
    if baseline + uplift_b >= 1.0:
        raise ValueError("baseline + uplift_b must be < 1.")

    rng = np.random.default_rng(seed)

    groups = np.array(["A"] * (n_users // 2) + ["B"] * (n_users - n_users // 2), dtype=object)
    rng.shuffle(groups)

    countries = rng.choice(["TR", "DE", "US", "FR"], size=n_users, p=[0.25, 0.20, 0.35, 0.20])
    devices = rng.choice(["mobile", "web"], size=n_users, p=[0.65, 0.35])
    pre_visits_7d = rng.poisson(lam=3.0, size=n_users)

    p = np.where(groups == "A", baseline, baseline + uplift_b)
    converted = rng.binomial(1, p, size=n_users)

    df = pd.DataFrame(
        {
            "user_id": np.arange(1, n_users + 1, dtype=int),
            "group": groups,
            "converted": converted.astype(int),
            "country": countries,
            "device": devices,
            "pre_visits_7d": pre_visits_7d.astype(int),
        }
    )

    write_csv(df, out_path)
    return df


def generate_ab_continuous(
    out_path: str | Path,
    seed: int,
    n_users: int = 20_000,
    effect: float = 0.2,
    corr_pre_post: float = 0.6,
) -> pd.DataFrame:
    """Generate deterministic continuous metric dataset for CUPED demo."""
    if n_users <= 1:
        raise ValueError("n_users must be greater than 1.")
    if not (-0.99 < corr_pre_post < 0.99):
        raise ValueError("corr_pre_post must be in (-0.99, 0.99).")

    rng = np.random.default_rng(seed)

    groups = np.array(["A"] * (n_users // 2) + ["B"] * (n_users - n_users // 2), dtype=object)
    rng.shuffle(groups)

    z1 = rng.normal(loc=0.0, scale=1.0, size=n_users)
    z2 = rng.normal(loc=0.0, scale=1.0, size=n_users)

    pre_metric = 10.0 + 2.5 * z1
    post_latent = corr_pre_post * z1 + math.sqrt(1.0 - corr_pre_post**2) * z2
    post_metric = 10.0 + 2.5 * post_latent + (groups == "B").astype(float) * effect

    df = pd.DataFrame(
        {
            "user_id": np.arange(1, n_users + 1, dtype=int),
            "group": groups,
            "pre_metric": pre_metric.astype(float),
            "post_metric": post_metric.astype(float),
        }
    )

    write_csv(df, out_path)
    return df

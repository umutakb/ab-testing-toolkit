"""CUPED implementation for continuous outcome metrics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import ttest_ind


def cuped_effect(
    df: pd.DataFrame,
    group_col: str,
    pre_col: str,
    post_col: str,
) -> dict[str, Any]:
    """Estimate treatment effect with CUPED adjustment.

    CUPED formula:
        theta = cov(pre, post) / var(pre)
        post_adj = post - theta * (pre - mean(pre))
    """
    required_cols = {group_col, pre_col, post_col}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    groups = set(df[group_col].dropna().unique().tolist())
    if groups != {"A", "B"}:
        raise ValueError("group_col must contain exactly two groups: 'A' and 'B'.")

    pre = df[pre_col].astype(float).to_numpy()
    post = df[post_col].astype(float).to_numpy()

    var_pre = float(np.var(pre, ddof=0))
    if var_pre == 0.0:
        raise ValueError("pre metric has zero variance; CUPED cannot be computed.")

    cov_pre_post = float(np.cov(pre, post, ddof=0)[0, 1])
    theta = cov_pre_post / var_pre

    pre_mean = float(np.mean(pre))
    post_adj = post - theta * (pre - pre_mean)

    df_work = df.copy()
    df_work["_post_adj"] = post_adj

    a_adj = df_work.loc[df_work[group_col] == "A", "_post_adj"].to_numpy(dtype=float)
    b_adj = df_work.loc[df_work[group_col] == "B", "_post_adj"].to_numpy(dtype=float)

    a_raw = df_work.loc[df_work[group_col] == "A", post_col].to_numpy(dtype=float)
    b_raw = df_work.loc[df_work[group_col] == "B", post_col].to_numpy(dtype=float)

    mean_a_adj = float(np.mean(a_adj))
    mean_b_adj = float(np.mean(b_adj))
    mean_a_raw = float(np.mean(a_raw))
    mean_b_raw = float(np.mean(b_raw))

    t_stat, p_value = ttest_ind(b_adj, a_adj, equal_var=False)

    raw_var = float(np.var(post, ddof=1))
    adj_var = float(np.var(post_adj, ddof=1))
    variance_reduction_pct = 100.0 * (1.0 - (adj_var / raw_var)) if raw_var > 0 else 0.0

    return {
        "theta": float(theta),
        "n_A": int(a_adj.size),
        "n_B": int(b_adj.size),
        "mean_post_raw_A": mean_a_raw,
        "mean_post_raw_B": mean_b_raw,
        "mean_post_adj_A": mean_a_adj,
        "mean_post_adj_B": mean_b_adj,
        "difference_adj_B_minus_A": float(mean_b_adj - mean_a_adj),
        "p_value": float(p_value),
        "t_stat": float(t_stat),
        "variance_reduction_pct": float(variance_reduction_pct),
    }

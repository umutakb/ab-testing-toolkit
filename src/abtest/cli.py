"""Argparse CLI entrypoint for ab-testing-toolkit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from abtest.cuped import cuped_effect
from abtest.io import read_csv
from abtest.power import mde_for_sample_size, power_for_sample_size, sample_size_for_mde
from abtest.reporting import format_kv_table, to_json
from abtest.simulate import generate_ab_binary, generate_ab_continuous
from abtest.stats import absolute_diff, diff_in_proportions_ci, two_proportion_ztest, uplift


def _emit(payload: dict[str, Any], output_format: str, title: str) -> None:
    if output_format == "json":
        print(to_json(payload))
        return

    rows = list(payload.items())
    print(format_kv_table(rows, title=title))


def _resolve_metric_column(df: pd.DataFrame, metric: str) -> str:
    if metric in df.columns:
        return metric
    if metric == "conversion" and "converted" in df.columns:
        return "converted"
    raise ValueError(f"Metric column not found: {metric}")


def _handle_simulate(args: argparse.Namespace) -> int:
    binary_df = generate_ab_binary(
        out_path=args.out,
        seed=args.seed,
        n_users=args.n_users,
        baseline=args.baseline,
        uplift_b=args.uplift_b,
    )
    cont_df = generate_ab_continuous(
        out_path=args.continuous_out,
        seed=args.seed,
        n_users=args.n_users,
        effect=args.effect,
        corr_pre_post=args.corr_pre_post,
    )

    payload = {
        "seed": args.seed,
        "binary_output": str(Path(args.out)),
        "continuous_output": str(Path(args.continuous_out)),
        "rows_binary": int(len(binary_df)),
        "rows_continuous": int(len(cont_df)),
    }
    _emit(payload, args.format, "Simulation Summary")
    return 0


def _handle_analyze(args: argparse.Namespace) -> int:
    df = read_csv(args.data)

    if args.group_col not in df.columns:
        raise ValueError(f"Group column not found: {args.group_col}")

    metric_col = _resolve_metric_column(df, args.metric)
    series = df[metric_col]
    if not set(series.dropna().unique().tolist()).issubset({0, 1}):
        raise ValueError(f"Metric must be binary (0/1): {metric_col}")

    if not {"A", "B"}.issubset(set(df[args.group_col].unique().tolist())):
        raise ValueError("Group column must include both A and B groups.")

    a_mask = df[args.group_col] == "A"
    b_mask = df[args.group_col] == "B"

    n_a = int(a_mask.sum())
    n_b = int(b_mask.sum())
    count_a = int(df.loc[a_mask, metric_col].sum())
    count_b = int(df.loc[b_mask, metric_col].sum())

    p_a = count_a / n_a
    p_b = count_b / n_b

    z_stat, p_value = two_proportion_ztest(count_a, n_a, count_b, n_b)
    ci_low, ci_high = diff_in_proportions_ci(p_a, n_a, p_b, n_b, alpha=args.alpha)

    payload = {
        "metric": metric_col,
        "n_A": n_a,
        "n_B": n_b,
        "conversions_A": count_a,
        "conversions_B": count_b,
        "rate_A": p_a,
        "rate_B": p_b,
        "absolute_diff_B_minus_A": absolute_diff(p_a, p_b),
        "uplift_B_vs_A": uplift(p_a, p_b),
        "z_stat": z_stat,
        "p_value": p_value,
        "ci95_low": ci_low,
        "ci95_high": ci_high,
    }

    _emit(payload, args.format, "A/B Analysis Summary")
    return 0


def _handle_power(args: argparse.Namespace) -> int:
    n_per_group = sample_size_for_mde(
        baseline=args.baseline,
        mde_abs=args.mde,
        alpha=args.alpha,
        power=args.power,
        ratio=args.ratio,
    )

    achieved_power = power_for_sample_size(
        baseline=args.baseline,
        mde_abs=args.mde,
        n_per_group=n_per_group,
        alpha=args.alpha,
        ratio=args.ratio,
    )

    payload = {
        "baseline": args.baseline,
        "mde_abs": args.mde,
        "alpha": args.alpha,
        "target_power": args.power,
        "ratio": args.ratio,
        "n_per_group": n_per_group,
        "achieved_power_at_n": achieved_power,
    }
    _emit(payload, args.format, "Power / Sample Size Summary")
    return 0


def _handle_sample_size(args: argparse.Namespace) -> int:
    # Alias of `power` command for discoverability.
    return _handle_power(args)


def _handle_mde(args: argparse.Namespace) -> int:
    mde_abs = mde_for_sample_size(
        baseline=args.baseline,
        n_per_group=args.n_per_group,
        alpha=args.alpha,
        power=args.power,
    )

    achieved_power = power_for_sample_size(
        baseline=args.baseline,
        mde_abs=mde_abs,
        n_per_group=args.n_per_group,
        alpha=args.alpha,
    )

    payload = {
        "baseline": args.baseline,
        "n_per_group": args.n_per_group,
        "alpha": args.alpha,
        "target_power": args.power,
        "mde_abs": mde_abs,
        "achieved_power": achieved_power,
    }
    _emit(payload, args.format, "MDE Summary")
    return 0


def _handle_cuped(args: argparse.Namespace) -> int:
    df = read_csv(args.data)
    payload = cuped_effect(
        df=df,
        group_col=args.group,
        pre_col=args.pre,
        post_col=args.post,
    )
    _emit(payload, args.format, "CUPED Summary")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(prog="abtest", description="A/B testing toolkit CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_sim = subparsers.add_parser("simulate", help="Generate deterministic demo datasets")
    p_sim.add_argument("--out", default="data/ab.csv", help="Output CSV path for binary dataset")
    p_sim.add_argument(
        "--continuous-out",
        default="data/ab_continuous.csv",
        help="Output CSV path for continuous CUPED dataset",
    )
    p_sim.add_argument("--seed", type=int, default=42, help="Random seed")
    p_sim.add_argument("--n-users", type=int, default=20_000, help="Number of users")
    p_sim.add_argument("--baseline", type=float, default=0.10, help="Baseline conversion for A")
    p_sim.add_argument("--uplift-b", type=float, default=0.015, help="Absolute uplift for B")
    p_sim.add_argument("--effect", type=float, default=0.2, help="Continuous effect for B")
    p_sim.add_argument("--corr-pre-post", type=float, default=0.6, help="pre/post correlation")
    p_sim.add_argument("--format", choices=["text", "json"], default="text")
    p_sim.set_defaults(func=_handle_simulate)

    p_analyze = subparsers.add_parser("analyze", help="Analyze binary conversion metric from CSV")
    p_analyze.add_argument("--data", required=True, help="Input CSV path")
    p_analyze.add_argument(
        "--metric",
        default="converted",
        help="Binary metric column. Alias: conversion -> converted",
    )
    p_analyze.add_argument("--group-col", default="group", help="Group column (A/B)")
    p_analyze.add_argument("--alpha", type=float, default=0.05)
    p_analyze.add_argument("--format", choices=["text", "json"], default="text")
    p_analyze.set_defaults(func=_handle_analyze)

    p_power = subparsers.add_parser("power", help="Compute required sample size for target MDE")
    p_power.add_argument("--baseline", type=float, required=True)
    p_power.add_argument("--mde", type=float, required=True)
    p_power.add_argument("--alpha", type=float, default=0.05)
    p_power.add_argument("--power", type=float, default=0.80)
    p_power.add_argument("--ratio", type=float, default=1.0)
    p_power.add_argument("--format", choices=["text", "json"], default="text")
    p_power.set_defaults(func=_handle_power)

    p_sample = subparsers.add_parser("sample-size", help="Alias for power command")
    p_sample.add_argument("--baseline", type=float, required=True)
    p_sample.add_argument("--mde", type=float, required=True)
    p_sample.add_argument("--alpha", type=float, default=0.05)
    p_sample.add_argument("--power", type=float, default=0.80)
    p_sample.add_argument("--ratio", type=float, default=1.0)
    p_sample.add_argument("--format", choices=["text", "json"], default="text")
    p_sample.set_defaults(func=_handle_sample_size)

    p_mde = subparsers.add_parser("mde", help="Compute detectable MDE for fixed sample size")
    p_mde.add_argument("--baseline", type=float, required=True)
    p_mde.add_argument("--n-per-group", type=int, required=True)
    p_mde.add_argument("--alpha", type=float, default=0.05)
    p_mde.add_argument("--power", type=float, default=0.80)
    p_mde.add_argument("--format", choices=["text", "json"], default="text")
    p_mde.set_defaults(func=_handle_mde)

    p_cuped = subparsers.add_parser("cuped", help="Run CUPED effect analysis on continuous metric")
    p_cuped.add_argument("--data", required=True, help="Input CSV path")
    p_cuped.add_argument("--pre", required=True, help="Pre-period metric column")
    p_cuped.add_argument("--post", required=True, help="Post-period metric column")
    p_cuped.add_argument("--group", default="group", help="Group column (A/B)")
    p_cuped.add_argument("--format", choices=["text", "json"], default="text")
    p_cuped.set_defaults(func=_handle_cuped)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return int(args.func(args))
    except (FileNotFoundError, ValueError, KeyError, pd.errors.ParserError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

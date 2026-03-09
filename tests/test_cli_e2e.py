import json
import shutil
import subprocess
import sys
from pathlib import Path


def _cli_base_cmd() -> list[str]:
    exe = shutil.which("abtest")
    if exe:
        return [exe]
    return [sys.executable, "-m", "abtest.cli"]


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def test_cli_simulate_analyze_power(tmp_path: Path) -> None:
    base = _cli_base_cmd()
    binary_path = tmp_path / "ab.csv"
    continuous_path = tmp_path / "ab_continuous.csv"

    simulate_cmd = base + [
        "simulate",
        "--out",
        str(binary_path),
        "--continuous-out",
        str(continuous_path),
        "--seed",
        "42",
        "--n-users",
        "4000",
    ]
    sim = _run(simulate_cmd)
    assert sim.returncode == 0, sim.stderr
    assert binary_path.exists()
    assert continuous_path.exists()

    analyze_cmd = base + [
        "analyze",
        "--data",
        str(binary_path),
        "--metric",
        "conversion",
    ]
    analysis = _run(analyze_cmd)
    assert analysis.returncode == 0, analysis.stderr
    assert "p_value" in analysis.stdout
    assert "absolute_diff_B_minus_A" in analysis.stdout

    power_cmd = base + [
        "power",
        "--baseline",
        "0.10",
        "--mde",
        "0.02",
        "--alpha",
        "0.05",
        "--power",
        "0.80",
        "--format",
        "json",
    ]
    power = _run(power_cmd)
    assert power.returncode == 0, power.stderr
    payload = json.loads(power.stdout)
    assert "n_per_group" in payload
    assert payload["n_per_group"] > 0

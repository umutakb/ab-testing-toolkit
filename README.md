# ab-testing-toolkit

[![CI](https://github.com/umutakb/ab-testing-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/umutakb/ab-testing-toolkit/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A lightweight, production-style Python toolkit for A/B experimentation workflows:
- deterministic data simulation
- binary conversion analysis (uplift, z-test, CI)
- power / sample size / MDE calculations
- CUPED analysis for continuous metrics
- CLI output in human-readable text or JSON

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e .
```

Or use Makefile:

```bash
make install
```

## Quickstart

Generate deterministic demo data:

```bash
abtest simulate --out data/ab.csv --seed 42
```

Analyze binary conversion:

```bash
abtest analyze --data data/ab.csv --metric conversion
```

Power / sample size for a target MDE:

```bash
abtest power --baseline 0.10 --mde 0.02 --alpha 0.05 --power 0.80
```

MDE for fixed sample size:

```bash
abtest mde --baseline 0.10 --n-per-group 5000 --alpha 0.05 --power 0.80
```

Alias command:

```bash
abtest sample-size --baseline 0.10 --mde 0.02 --alpha 0.05 --power 0.80
```

CUPED analysis:

```bash
abtest cuped --data data/ab_continuous.csv --pre pre_metric --post post_metric --group group
```

Machine-readable output:

```bash
abtest analyze --data data/ab.csv --metric conversion --format json
```

## Interpreting Results

- `absolute_diff_B_minus_A`: absolute conversion difference (B - A)
- `uplift_B_vs_A`: relative lift `(B - A) / A`
- `p_value`: significance of the two-proportion z-test
- `ci95_low`, `ci95_high`: 95% CI for conversion difference
- CUPED output includes:
  - `theta`
  - adjusted group means
  - adjusted difference and p-value
  - `variance_reduction_pct`

## Data Schemas

`data/ab.csv`
- `user_id` (int)
- `group` (A/B)
- `converted` (0/1)
- `country` (TR, DE, US, FR)
- `device` (mobile, web)
- `pre_visits_7d` (int)

`data/ab_continuous.csv`
- `user_id` (int)
- `group` (A/B)
- `pre_metric` (float)
- `post_metric` (float)

## Development

```bash
make demo
make test
make lint
```

## Folder Structure

```text
ab-testing-toolkit/
  README.md
  LICENSE
  CONTRIBUTING.md
  Makefile
  pyproject.toml
  src/abtest/
    __init__.py
    cli.py
    io.py
    simulate.py
    stats.py
    power.py
    cuped.py
    reporting.py
  tests/
    test_power.py
    test_stats.py
    test_cli_e2e.py
  .github/workflows/ci.yml
  data/
  artifacts/
```

## CI

GitHub Actions runs tests on push and pull requests for Python 3.11 and 3.12.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT License. See [LICENSE](LICENSE).

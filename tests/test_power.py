import pytest

from abtest.power import mde_for_sample_size, power_for_sample_size, sample_size_for_mde


def test_sample_size_increases_when_mde_decreases() -> None:
    n_large_mde = sample_size_for_mde(baseline=0.10, mde_abs=0.03, alpha=0.05, power=0.80)
    n_small_mde = sample_size_for_mde(baseline=0.10, mde_abs=0.02, alpha=0.05, power=0.80)
    assert n_small_mde > n_large_mde


def test_power_increases_with_sample_size() -> None:
    p_small = power_for_sample_size(baseline=0.10, mde_abs=0.02, n_per_group=1_000, alpha=0.05)
    p_large = power_for_sample_size(baseline=0.10, mde_abs=0.02, n_per_group=5_000, alpha=0.05)
    assert p_large > p_small


def test_validations_raise_value_error() -> None:
    with pytest.raises(ValueError):
        sample_size_for_mde(baseline=1.20, mde_abs=0.02)

    with pytest.raises(ValueError):
        mde_for_sample_size(baseline=0.10, n_per_group=1)

    with pytest.raises(ValueError):
        power_for_sample_size(baseline=0.10, mde_abs=0.95, n_per_group=100)

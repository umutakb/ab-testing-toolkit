from abtest.stats import diff_in_proportions_ci, two_proportion_ztest


def test_identical_conversions_high_p_value() -> None:
    z_stat, p_value = two_proportion_ztest(count_a=100, n_a=1000, count_b=100, n_b=1000)
    assert abs(z_stat) < 1e-9
    assert p_value > 0.80


def test_higher_b_conversion_small_p_value() -> None:
    _, p_value = two_proportion_ztest(count_a=1000, n_a=10000, count_b=1200, n_b=10000)
    assert p_value < 0.01


def test_ci_contains_observed_difference() -> None:
    p_a, n_a = 0.10, 1000
    p_b, n_b = 0.12, 1000
    lo, hi = diff_in_proportions_ci(p_a=p_a, n_a=n_a, p_b=p_b, n_b=n_b, alpha=0.05)
    observed_diff = p_b - p_a
    assert lo <= observed_diff <= hi

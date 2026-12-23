import math

import numpy as np
import pytest

from src.simulation import lognormal_parameters, simulate, theoretical_moments


def test_log_parameters_recover_dollar_moments():
    mu, sigma = lognormal_parameters(5000, 7500)
    mean = math.exp(mu + sigma**2 / 2)
    assert mean == pytest.approx(5000)
    assert mean**2 * math.expm1(sigma**2) == pytest.approx(7500**2)


def test_portfolio_moments():
    assert theoretical_moments(500, 5000, 7500) == (2_500_000, 40_625_000_000)


@pytest.mark.parametrize("mean,sd", [(0, 3), (-5, 2), (5, -2), (float("inf"), 2), (1, float("nan"))])
def test_invalid_severity(mean, sd):
    with pytest.raises(ValueError, match="Severity"):
        lognormal_parameters(mean, sd)


def test_invalid_frequency():
    with pytest.raises(ValueError, match="Frequency"):
        simulate(10, -0.1, 10, 3, 25, 1)


def test_zero_frequency():
    counts, losses = simulate(100, 0, 20, 15, 50, 42)
    assert not counts.any() and not losses.any()


def test_zero_claim_years_and_grouping():
    counts, losses = simulate(10, 0.05, 50, 0, 2013, 42)
    assert 0 < (counts == 0).sum() < len(counts)
    np.testing.assert_allclose(losses, counts * 50)


def test_reproducible_nonnegative():
    args = (100, 0.05, 5000, 7500, 2040, 42)
    counts, losses = simulate(*args)
    assert (losses >= 0).all()
    np.testing.assert_array_equal((counts, losses), simulate(*args))


def test_mean_within_five_standard_errors():
    _, losses = simulate(1000, 0.05, 5000, 7500, 10_000, 42)
    mean, variance = theoretical_moments(50, 5000, 7500)
    assert abs(losses.mean() - mean) < 5 * math.sqrt(variance / len(losses))

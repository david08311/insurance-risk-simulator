import numpy as np
import pytest

from src.stress_testing import run_scenarios


def test_stress_paths():
    config = dict(policies=100, frequency=0.05, mean=5000, sd=7500, years=2000, seed=42)
    data, results = run_scenarios(config)
    assert results["Frequency"].tolist() == [1, 1, 1.2, 1.2, 1.3]
    assert results["Severity"].tolist() == [1, 1.1, 1, 1.25, 1.5]
    np.testing.assert_allclose(data["Claims Inflation"], 1.1 * data["Base Case"])
    np.testing.assert_allclose(data["Severe Stress"], 1.25 * data["Increased Claim Frequency"])
    assert (data["Increased Claim Frequency"] >= data["Base Case"]).all()
    assert (data["Extreme Stress"] >= data["Severe Stress"]).all()
    for _, row in results.iterrows():
        expected = 5 * 5000 * row["Frequency"] * row["Severity"]
        variance = 5 * row["Frequency"] * (5000**2 + 7500**2) * row["Severity"]**2
        assert abs(row["Expected loss"] - expected) < 5 * np.sqrt(variance / config["years"])
        assert row["Unexpected loss"] == pytest.approx(row["99% VaR"] - row["Expected loss"])
        assert row["Illustrative capital"] == pytest.approx(row["99% ES"] - row["Expected loss"])
    assert results.loc[1, "Capital change"] == pytest.approx(0.1)
    assert results.loc[1, "Standard deviation"] == pytest.approx(results.loc[0, "Standard deviation"] * 1.1)

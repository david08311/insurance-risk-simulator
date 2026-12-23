"""Pair scenarios by adding independent extra claims to the same base years."""
import pandas as pd

from .risk_metrics import summarize
from .simulation import simulate

SCENARIOS = [
    ("Base Case", 1.00, 1.00),
    ("Claims Inflation", 1.00, 1.10),
    ("Increased Claim Frequency", 1.20, 1.00),
    ("Severe Stress", 1.20, 1.25),
    ("Extreme Stress", 1.30, 1.50),
]


def run_scenarios(config):
    counts, base = simulate(**config)
    # Independent Poisson counts add. Draw only the increase at each new rate.
    pools = {1.0: base}
    previous = 1.0
    for step, factor in enumerate(sorted({f for _, f, _ in SCENARIOS if f > 1}), 1):
        extra = config.copy()
        extra["frequency"] *= factor - previous
        extra["seed"] += step
        _, additional_losses = simulate(**extra)
        pools[factor] = pools[previous] + additional_losses
        previous = factor

    rows = []
    data = pd.DataFrame({"Year": range(1, len(base) + 1), "Base claims": counts})
    for name, frequency, severity in SCENARIOS:
        # Scaling each claim is equivalent to scaling the sum for that year.
        data[name] = pools[frequency] * severity
        metrics = summarize(data[name].to_numpy())
        rows.append({"Scenario": name, "Frequency": frequency, "Severity": severity, **metrics})
    results = pd.DataFrame(rows)
    for metric, label in [("Expected loss", "Loss change"), ("Illustrative capital", "Capital change")]:
        baseline = results.loc[0, metric]
        results[label] = results[metric] / baseline - 1 if baseline else float("nan")
    return data, results

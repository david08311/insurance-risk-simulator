"""Annual losses are nonnegative CAD amounts."""
from decimal import Decimal
from math import ceil, sqrt

import numpy as np
import pandas as pd

from .simulation import theoretical_moments


def tail_metrics(losses, confidence):
    """Nearest-rank VaR and average of the top tail, with fractional boundary weight."""
    if not 0 < confidence < 1:
        raise ValueError("Confidence must be strictly between 0 and 1.")
    values = np.asarray(losses, dtype=float)
    if values.size == 0 or values.ndim != 1 or not np.isfinite(values).all():
        raise ValueError("Supply a nonempty vector of finite losses.")
    ordered = np.sort(values)
    # Exact decimal ranks keep the 99th percentile at rank 99,000 of 100,000.
    position = len(ordered) * Decimal(str(confidence))
    rank = ceil(position)
    var = ordered[rank - 1]
    tail_size = float(len(ordered) - position)
    # Each tail observation contributes VaR plus its excess over VaR.
    # A fractional observation at the boundary has zero excess.
    excess = ordered[rank:] - var
    return var, var + excess.sum() / tail_size


def summarize(losses):
    var95, es95 = tail_metrics(losses, 0.95)
    var99, es99 = tail_metrics(losses, 0.99)
    average = np.mean(losses)
    return {
        "Expected loss": average, "Median": np.median(losses),
        "Standard deviation": np.std(losses), "Minimum": np.min(losses),
        "Maximum": np.max(losses), "95% VaR": var95, "99% VaR": var99,
        "95% ES": es95, "99% ES": es99,
        "Unexpected loss": var99 - average, "Illustrative capital": es99 - average,
    }


def validate(losses, config):
    rate = config["policies"] * config["frequency"]
    mean, variance = theoretical_moments(rate, config["mean"], config["sd"])
    rows = []
    for label, theory, observed in [
        ("Mean (CAD)", mean, losses.mean()),
        ("Variance (CAD²)", variance, losses.var()),
        ("Standard deviation (CAD)", sqrt(variance), losses.std()),
    ]:
        gap = abs(observed - theory)
        rows.append([label, theory, observed, gap, gap / theory if theory else None])
    table = pd.DataFrame(rows, columns=["Measure", "Theory", "Simulated", "Absolute gap", "Relative gap"])
    table.loc[0, "Mean MCSE (CAD)"] = sqrt(variance / len(losses))
    return table


def convergence(losses):
    rows = []
    for size in sorted({1000, 10_000, 100_000, len(losses)}):
        if size <= len(losses):
            sample = losses[:size]
            var, es = tail_metrics(sample, 0.99)
            rows.append([size, sample.mean(), var, es])
    return pd.DataFrame(rows, columns=["Years", "Expected loss", "99% VaR", "99% ES"])

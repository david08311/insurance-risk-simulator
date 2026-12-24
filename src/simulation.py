"""One observation represents one hypothetical portfolio year."""
import math

import numpy as np


def lognormal_parameters(mean, sd):
    """Convert claim amounts in CAD to the mean and SD of log(claim)."""
    if not math.isfinite(mean) or mean <= 0 or not math.isfinite(sd) or sd < 0:
        raise ValueError("Severity requires a finite positive mean and finite nonnegative SD.")
    log_variance = math.log1p((sd / mean) ** 2)
    return math.log(mean) - log_variance / 2, math.sqrt(log_variance)


def theoretical_moments(rate, mean, sd):
    return rate * mean, rate * (sd**2 + mean**2)


def simulate(policies, frequency, mean, sd, years, seed):
    """Return annual claim counts and losses. Sample severities in batches."""
    for name, value in (("policies", policies), ("years", years)):
        if not isinstance(value, (int, np.integer)) or value < 1:
            raise ValueError(f"{name} must be a positive integer.")
    if not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("Seed must be a nonnegative integer.")
    if not math.isfinite(frequency) or frequency < 0:
        raise ValueError("Frequency must be finite and nonnegative.")
    mu, sigma = lognormal_parameters(mean, sd)
    rng = np.random.default_rng(seed)
    rate = policies * frequency
    counts = rng.poisson(rate, years)
    if sd == 0:
        return counts, counts * float(mean)
    losses = np.zeros(years)
    # Target roughly half a million individual amounts per batch.
    batch_size = max(1, min(1000, int(500_000 / max(rate, 1))))
    for start in range(0, years, batch_size):
        batch = counts[start:start + batch_size]
        active = np.flatnonzero(batch)
        if active.size == 0:
            continue
        amounts = rng.lognormal(mu, sigma, size=batch.sum())
        # For counts [2, 0, 3], sum groups starting at 0 and 2 into years 0 and 2.
        offsets = np.cumsum(batch[active]) - batch[active]
        losses[start + active] = np.add.reduceat(amounts, offsets)
    return counts, losses

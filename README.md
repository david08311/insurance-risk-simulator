# Insurance Portfolio Risk & Stress Testing Simulator

How much more could annual claims cost if policyholders file more claims or each claim becomes more expensive? This Python project simulates **100,000 possible years for 10,000 hypothetical policies** and compares five scenarios. All dollar amounts are CAD.

**Base case.** Annual claims averaged **$2,500,072**. The 99th percentile was **$3,010,230**, and the 1,000 costliest years averaged **$3,100,515**. The gap between that tail average and the overall mean was **$600,443**.

[Excel dashboard](outputs/insurance_risk_dashboard.xlsx) · [Learning guide](LEARNING_GUIDE.md) · [Full results](outputs/stress_test_results.csv)

![Base case histogram with mean, VaR thresholds and losses above 99% VaR shaded](charts/loss_distribution.png)

## What changed under stress?

The figures below come from the supplied seed-42 run. Dollar figures are rounded after calculation. Changes compare each row with the base case.

| Scenario | Frequency × | Severity × | Mean | 99% VaR | 99% ES | Capital | Mean change | Capital change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base case | 1.00 | 1.00 | 2,500,072 | 3,010,230 | 3,100,515 | 600,443 | 0% | 0% |
| Claims inflation | 1.00 | 1.10 | 2,750,079 | 3,311,253 | 3,410,566 | 660,487 | 10.00% | 10.00% |
| Increased claim frequency | 1.20 | 1.00 | 3,000,521 | 3,552,393 | 3,652,112 | 651,590 | 20.02% | 8.52% |
| Severe stress | 1.20 | 1.25 | 3,750,652 | 4,440,491 | 4,565,140 | 814,488 | 50.02% | 35.65% |
| Extreme stress | 1.30 | 1.50 | 4,875,824 | 5,737,853 | 5,890,191 | 1,014,366 | 95.03% | 68.94% |

Extreme stress added **$413,923** in illustrative capital. A 20% frequency increase raised mean losses by 20.02% and capital by 8.52% in this run. Under independent arrivals, annual loss variance grows in proportion to frequency, so annual standard deviation grows by only 9.54%. The exact capital change also depends on the shape of the tail. In comparison, 10% inflation scales every claim and both measures by exactly 10%.

![Mean, 99% VaR and 99% ES for all scenarios](charts/stress_comparison.png)

## Reproduce the analysis

Open the project folder in VS Code. In **Terminal → New Terminal** on macOS, run the following commands. Tested with Python 3.14.0. The first two commands set up a fresh environment.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python main.py
```

NumPy draws claims, Pandas organizes results, Matplotlib writes PNGs, XlsxWriter builds the workbook and pytest checks the model. After installation, the analysis runs offline. Edit the single row in [assumptions.csv](data/assumptions.csv) and rerun `main.py` to replace the generated reports in `outputs/` and `charts/`. The findings in this README describe the original run.

In Excel, choose a scenario in **Executive Dashboard → C5**. Four INDEX/MATCH formulas retrieve precomputed results from Stress Testing. The charts always show the base distribution and all scenarios. Simulation Data contains annual losses for each scenario, with the same trial on each row. Excel displays the inputs for reference. Python runs the simulation.

## Model

The annual claim count $N$ follows a Poisson distribution with mean $\lambda$. Each claim costs $X_i$, and the annual loss $S$ is the sum of those costs.

$$
\lambda = 10{,}000 \times 0.05 = 500,\qquad S = \sum_{i=1}^{N} X_i
$$

A Poisson count represents independent arrivals at a constant rate and permits multiple claims per policy. Its variance equals its mean, which can understate variability when events cluster. Each independent claim has a positive, right-skewed lognormal size. For arithmetic mean $m=5000$ and standard deviation $s=7500$, NumPy needs the parameters of the **log amounts**.

$$
\sigma^2=\ln(1+s^2/m^2),\qquad \sigma=\sqrt{\sigma^2},\qquad \mu=\ln(m)-\sigma^2/2
$$

The engine draws all annual counts first and sums individual amounts in batches of up to 1,000 years. Empty years cost zero. Each trial is independent within a scenario. Scenarios share base claims (seed 42). Separate generators with seeds 43 and 44 add independent Poisson claims for the next 20% and 10% of base frequency respectively. This pairs the comparisons and gives the intended total rates of 500, 600 and 650.

Multiplying every claim by a positive factor scales both its mean and SD, preserving their ratio. All annual totals scale by the same factor and retain their order. The mean, percentiles and tail averages therefore scale linearly. The sensitivity chart applies this identity in 5% steps.

![Claims inflation from zero to fifty percent at unchanged frequency](charts/sensitivity_analysis.png)

## Reading the risk measures

- **Expected loss** estimates average annual claims. The median splits trials in half. Variance and SD describe the simulated years using divisor $n$. This makes the variance estimate slightly low on average when estimating the underlying variance (0.001% at 100,000 trials). Minima and maxima are sample extremes.
- **VaR** at confidence $p$ is the loss at ascending rank $\lceil np\rceil$, starting at 1. At 99%, at most 1% of simulated losses exceed this threshold.
- **Expected Shortfall (ES)** averages the largest $n(1-p)$ observations, weighting the next loss by any fractional remainder. Ties fill only the required weight. With 100,000 years, 95% ES uses 5,000 years and 99% ES uses 1,000.
- **Unexpected loss** is 99% VaR less mean ($510,158). **Illustrative capital** is 99% ES less mean ($600,443). The latter includes the severity of outcomes beyond the threshold. CSV changes are decimal fractions, with undefined changes marked `n.a.`.

## Validation

With independent claim counts and sizes, the expected annual loss is $E[S] = \lambda m$ and the annual loss variance is $V = \lambda(s^2 + m^2)$. For $n$ simulated years, the Monte Carlo standard error of the mean is $\sqrt{V/n}$, or **CAD 637.38** here.

| Base measure | Theory | Simulation | Absolute gap | Gap / theory |
|---|---:|---:|---:|---:|
| Mean (CAD) | 2,500,000.00 | 2,500,071.57 | 71.57 | 0.0029% |
| Variance (CAD²) | 40,625,000,000 | 40,460,504,110 | 164,495,890 | 0.4049% |
| SD (CAD) | 201,556.44 | 201,147.97 | 408.48 | 0.2027% |

The mean was 0.11 standard errors above theory. That check covers the mean only. The first 1,000 trials contributed just 10 observations to 99% ES. At 100,000 trials, 1,000 outcomes informed the estimate. A single expensive year has more influence in the smaller tail. The [nested samples](outputs/convergence.csv) share observations, so their agreement alone cannot establish tail accuracy.

| First years | Mean | 99% VaR | 99% ES |
|---:|---:|---:|---:|
| 1,000 | 2,493,364 | 3,048,008 | 3,136,237 |
| 10,000 | 2,501,484 | 3,011,495 | 3,099,823 |
| 100,000 | 2,500,072 | 3,010,230 | 3,100,515 |

## Scope and extensions

This educational model uses hypothetical inputs. It assumes identically distributed independent sizes, independent of counts. A common storm could increase both frequency and severity. The one-year gross loss excludes deductibles, policy limits, reinsurance, investment income, expenses and discounting. Capital is an illustrative measure only. Production pricing and regulatory capital calculations require additional data and methods.

Potential extensions include correlated catastrophe events, alternative severity tails and repeated seeds to estimate uncertainty in ES.

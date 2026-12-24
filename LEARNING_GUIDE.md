# How to explain the insurance simulator

## Start with one possible year

Think of 10,000 policies as 10,000 opportunities to file claims. An annual rate of 0.05 means five claims per 100 policies **on average**. A policy can have several claims. Multiplying gives 500 expected claims in a year.

**Frequency** answers “how many?” A Poisson draw is a random whole number around that average. Its variance, a measure of spread in squared units, is also 500. Its standard deviation is about 22.4 claims. A year with 520 claims would be quite ordinary in this model.

**Severity** answers “how much per claim?” Many repairs are relatively inexpensive and a few cost much more. A lognormal draw stays positive and allows a long right tail of large costs. Imagine drawing a number from a bell curve and raising $e$ to that power. NumPy needs the centre and spread of that bell curve. The inputs 5,000 and 7,500 describe the dollar amounts **after** exponentiation. The conversion in [simulation.py](src/simulation.py) works backwards from dollars to log amounts.

**Annual loss** is the sum of those claims. Three payments of $100, $250 and $650 cost $1,000 together. Zero claims cost zero. Monte Carlo simulation repeats this process to build a collection of possible annual totals. Each row is an alternative version of one year.

## A calculation you can do on paper

Pretend ten years produced these sorted losses in CAD. We use 80% so two years fit in the tail.

```text
0   100   100   200   200   300   300   400   500   900
```

1. Add the losses to get $3,000. Divide by 10 to get **$300 expected loss**.
2. Count eight places from the left. The 80% VaR is **$400**.
3. Average the last two losses. The 80% ES is **($500 + $900) / 2 = $700**.
4. Subtract the mean. The threshold gap is $100. The tail-average gap is $400. The project uses this same reasoning at 99%.
5. Replace $900 with $1,900. VaR stays $400 while ES rises to $1,200. This is the extra information ES captures.

At 85%, the worst 15% of ten years is 1.5 years. Give the largest loss full weight and the second largest half weight. With the original numbers, ES is $(900 + 0.5 \times 500)/1.5$, about **$766.67**. Equal losses at the boundary are interchangeable.

The Python function starts with the threshold of $500. Only the $900 year exceeds it, by $400. Spread that excess over 1.5 years and add it to the threshold. You get the same $766.67. This also explains why ES cannot fall below VaR.

## How the program fits together

Read [main.py](main.py) first. It takes one row of assumptions and passes it through these steps.

| File and function | What to follow |
|---|---|
| [simulation.py](src/simulation.py) · `simulate` | Draw counts. In each batch, generate exactly as many claim amounts as needed. Group them back into years. |
| [stress_testing.py](src/stress_testing.py) · `run_scenarios` | Add extra claims for higher frequency. Multiply annual sums for higher severity. Return annual data and one summary row per scenario. |
| [risk_metrics.py](src/risk_metrics.py) · `tail_metrics` and `summarize` | Sort losses for percentile and tail calculations. Subtract the average from VaR and ES to get the two gaps. |
| `validate` and `convergence` | Compare the results with theory and repeat the calculations on increasingly large portions of the same sample. |
| [visualization.py](src/visualization.py) · `plot_reports` | Plot the distribution, compare scenarios and scale the base metrics for inflation. |
| [excel_report.py](src/excel_report.py) · `write_report` | Write data and charts. Each Excel MATCH finds the selected row and INDEX returns a value from that row. |

**Trace the grouping yourself.** Suppose three years have counts `[2, 0, 3]` and claim amounts `[10, 20, 40, 50, 60]`. The first group starts at index 0 and the next at index 2. NumPy's `add.reduceat` adds each group. The code places $30 in year one and $150 in year three. The middle year keeps its initial zero. Batching limits memory even though the full base run expects about 50 million claims.

## Why compare scenarios this way?

A seed chooses a repeatable sequence of random numbers. Fixing the configuration, code and NumPy version lets you reproduce results. The first scenario uses seed 42. Independent extra streams add an average of 100 claims (seed 43) and then 50 more (seed 44). Independent Poisson counts add to a Poisson count with their combined mean. A large base claim stays in that year's stressed outcomes. This reduces random noise in comparisons.

- **Inflation** multiplies every payment by 1.10. A $5,000 average becomes $5,500 and the $7,500 SD becomes $8,250. The ratio SD / mean stays at 1.5. Every annual loss grows exactly 10%.
- **Higher frequency** adds claims. Under independence, the average scales with the count rate, while SD scales with its square root. A 20% higher rate increases theoretical SD by about 9.54%. That helps explain why the simulated capital gap grew only 8.52%. The ES gap also depends on the shape of the tail.
- **Extreme stress** combines the changes. The theoretical mean is $2,500,000 × 1.30 × 1.50 = $4,875,000. The simulation gave $4,875,824 rounded to dollars.

These scenarios ask what happens **if** conditions change. Their probabilities of occurring are unspecified.

## How to judge accuracy

The expected annual loss is 500 × $5,000 = $2,500,000. There are two sources of uncertainty. Even with a fixed count, individual claims vary. The count also changes from year to year. The two variance contributions are $500(7500^2)$ and $500(5000^2)$ in CAD². Their sum is 40,625,000,000. Taking its square root gives a typical annual spread of about $201,556.

The **standard error** describes how much an average would vary across independent reruns. Divide the theoretical annual spread by the square root of 100,000 to get about $637. The observed $72 gap is small on that scale. The 99% ES estimate uses only 1,000 tail years. It needs its own uncertainty assessment.

Matching theoretical values checks the implementation. Real claims can cluster during floods, repair costs can rise during shortages, and contracts can cap payouts. Those effects can change the tail even if the average looks right.

## Ten interview questions

1. **What business decision does the model inform?** It compares a typical claims budget with losses in costly years and estimates how that gap changes under stress.
2. **Why Poisson?** It represents counts under independent arrivals at a stable rate. I would compare historical count variance with the mean to look for clustering.
3. **Why lognormal?** Claim amounts are positive and can include rare large payments. I would check the fitted upper tail against actual claims before relying on it.
4. **Why simulate if you know the mean?** The mean is easy to calculate. Simulating the full distribution also gives percentiles and tail averages.
5. **What does 99% VaR mean?** The base threshold was about $3.01 million. About 1% of simulated years exceeded it. Larger losses remain possible.
6. **Why also report ES?** It averages those worst outcomes. Here they averaged $3.10 million, about $90,285 above the threshold.
7. **How did you validate the code?** I checked known small samples, zero claims, repeatability, and the simulated mean and variance against independent formulas.
8. **Why did you reuse claims across scenarios?** I wanted to isolate the stress. Scaling the same trial shows the exact inflation effect, and an independent stream adds only the extra claims for higher frequency.
9. **What does the capital figure mean?** It is the extra amount above average claims needed to reach the worst 1% average. A single year's total can exceed the mean plus this buffer. It is an educational benchmark.
10. **What would you improve first?** I would add a common event that affects multiple policies, then measure how clustering changes 99% ES at a similar average loss.

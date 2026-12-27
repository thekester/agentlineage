# Availability and residual risk

**Exploratory retrospective analysis.** The source is the [published replication](../factorial-preregistered/scenario_outcomes.csv). All 1,500 scenarios contributed four outcomes at eight realized inspections each. No new scenarios were generated. [Protocol and commands](../../docs/exploratory-workflows.md) · [Input digest](metadata.json)

![Mean completion and risk of any residual invalid version, with a second panel for exceedance curves](pareto.png)

| Policy | Mean completion | Mean invalid | Any invalid | At least 5 | p95 | p99 | CVaR 95 | Full and safe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Local | 86.83% | 1.708 | 59.93% | 11.20% | 7 | 10 | 8.57 | 33.40% |
| Local + descendants | 87.20% | 1.247 | 50.73% | 6.67% | 5 | 9 | 7.60 | 34.60% |
| Withdraw only | 92.75% | 1.915 | 60.27% | 13.40% | 8 | 12 | 10.55 | 38.33% |
| Targeted | 93.22% | 1.320 | 51.53% | 7.67% | 6 | 10 | 8.29 | 42.47% |

Two policies lie on the empirical frontier. With descendant withdrawal in both arms, continuing the agent increased mean completion by **6.02 percentage points** [5.28, 6.80] and the probability of at least one invalid version by **0.80 points** [0.20, 1.33]. It also increased the probability of *both* full completion and zero invalid versions by **7.87 points** [6.60, 9.13]. The last measure counts cases that finish all work safely. A case that avoids residual errors by leaving work unfinished fails that measure.

These are unadjusted 95% percentile intervals over 20,000 draws of 30 paired seed blocks. The tail statistics describe this sample. CVaR averages the worst 75 observations per arm, using only the required mass at the cutoff. The severity threshold of five was selected after inspection. The perfect validator, synthetic generator and common delayed intervention limit generalization. [Estimates](metrics.csv) · [Paired intervals](paired_intervals.csv) · [Exceedance curves](exceedance.csv)

## Individual outcomes

| Targeted versus | Fewer invalid | Same | More invalid | Largest increase |
| --- | ---: | ---: | ---: | ---: |
| Local | 237 | 1,218 | 45 | 7 |
| Local + descendants | 29 | 1,404 | 67 | 7 |
| Withdraw only | 240 | 1,260 | 0 | 0 |

In `case-1028`, targeted left 14 invalid versions and local left seven. Both completed one of six deliverables. The archived counts alone cannot establish the chain of events behind the difference. [Every ordered comparison](pairs.csv) reports separate residual and joint dominance counts. [Individual degradations](degradations.csv) contains one row per ordered comparison and case with higher residuals or lower completion. Filter on positive `extra_invalid` for residual regressions.

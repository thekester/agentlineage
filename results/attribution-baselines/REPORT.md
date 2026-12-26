# Competitive attribution baselines

This retrospective analysis evaluates the same 250 cases as the published attribution confirmation, using the same 20% periodic inspections and perfect validator. Of 161 true alerts, 101 from 53 scenarios had no observed origin. The time-only policy uses an 11-publication lag fixed from 83 alerts on a disjoint development cohort. [Protocol](../../docs/attribution-baselines.md) · [Run metadata](metadata.json)

| Policy | Top-1 on unobserved-origin alerts | Top-3 | MRR | Top-1 origins recovered out of 250 injected | Faulty scenarios with a correct origin out of 200 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Last writer | 0.0% | 0.0% | 0.000 | 48 | 47 |
| Validated | 0.0% | 0.0% | 0.000 | 48 | 47 |
| Random ancestor | 26.7% | 62.4% | 0.483 | 42 | 40 |
| Earliest ancestor | 33.7% | 79.2% | 0.566 | 38 | 37 |
| Latest ancestor | 21.8% | 64.4% | 0.467 | 42 | 40 |
| Highest out-degree | 35.6% | 66.3% | 0.554 | 42 | 41 |
| Highest centrality | 36.6% | 69.3% | 0.569 | 53 | 50 |
| Time only | 12.9% | 23.8% | 0.253 | 11 | 11 |
| Graph only | 32.7% | 77.2% | 0.545 | 37 | 36 |
| Truth oracle, outside comparison | 100% | 100% | 1.000 | 104 | 97 |

The chronological rule's +32.36-point scenario-weighted advantage over validated provenance reproduces on this restricted alert stratum. Its differences against random ancestor, latest ancestor, highest out-degree, highest centrality and graph-only all have paired 95% intervals that include zero. The earliest rule had the largest pooled top-three score among the tested non-oracle rankers in this subset, while centrality had the largest pooled top-one score. Among the 200 faulty scenarios, 103 had no true alert. Centrality had the highest end-to-end yield among the tested policies in this cohort, correctly attributing 53 injected origins across 50 scenarios. The detector exposed 104 of 250 origins. These comparisons are exploratory and distinguish ranking quality conditional on an alert from the chance to attribute a fault at all.

Every non-oracle ranker attempts an attribution on every alert. On the unobserved-origin subset, the mean connected graph distance is 1.01 hops for centrality and 1.33 for earliest ancestor, each on all 101 alerts. Time only averages 2.35 hops on the 66 alerts with a connected prediction. [All ranking metrics and denominators](ranking_summary.csv) · [Paired differences](paired_differences.csv) · [End-to-end metrics](end_to_end.csv) · [Alert rows](alerts.csv) · [All scenario rows](scenarios.csv)

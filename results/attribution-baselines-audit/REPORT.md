# Exploratory attribution audit

The audit reused 250 scenarios and the 20% periodic detector with perfect sign validation. All nine non-oracle rankers received an identical observable prefix at each of 161 alerts. The prior for the time-only baseline remains 11 publications, fitted from 83 alerts on a disjoint development cohort. [Protocol](../../docs/factorial-attribution-audit.md) · [Run metadata](metadata.json)

Of **250 injected origins**, the detector exposed **104** and missed **146**. Of 200 faulty scenarios, **103** produced no true alert. These failures contribute zero correct attributions in the end-to-end denominators. The truth oracle can assign all 104 exposed origins in this cohort. Its score measures the detector-conditioned ceiling.

| Ranker | Distinct origins attributed at top one, out of 250 | Distinct origins reached within top three, out of 250 |
| --- | ---: | ---: |
| Last writer | 48 | 48 |
| Validated provenance | 48 | 48 |
| Random ancestor | 42 | 79 |
| Earliest ancestor | 38 | 77 |
| Latest ancestor | 42 | 88 |
| Highest observable out-degree | 42 | 77 |
| Highest observable centrality | 53 | 83 |
| Time only | 11 | 23 |
| Graph only | 37 | 76 |
| Truth oracle | 104 | 104 |

On the 101 true alerts without an observed origin, earliest ancestor has the highest pooled top-three score among the tested non-oracles, at 79.2%. When all injected origins enter the denominator, latest ancestor reaches the most distinct origins in its top three, 88 of 250. Highest centrality leads the observed top-one count, at 53 of 250. The paired seed-block intervals adjusted across eight comparators do not establish top-one superiority for earliest ancestor over any of the competitive ancestor or graph baselines in the unobserved-origin subset. The different rankings reflect different denominators, repeated alerts for the same origin, and the choice of top-one or top-three scoring.

The analysis ran locally on Python 3.11.9 in 1.061 measured seconds including exports before the final metadata write. Five seed blocks, one synthetic generator and a perfect validator constrain the comparisons. [Overall and family-level end-to-end metrics](end_to_end.csv) · [One row per injected origin and policy](origins.csv) · [Alert-conditioned metrics](ranking_summary.csv) · [Paired uncertainty](paired_differences.csv) · [Scenario outcomes](scenarios.csv)

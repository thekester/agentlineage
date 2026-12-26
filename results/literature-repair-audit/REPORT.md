# Exploratory audit of decisive repairs

The study replayed the 250 historical cases in five seed blocks. It held each publication plan and source quantities fixed, then removed each possible subset of injections in the evaluator. Task success required every final deliverable quantity to equal its matched clean reference. The monitor continued to use the original 20% detector and causal-prefix rankings. [Protocol and commands](../../docs/literature-audit.md#controlled-repair-protocol)

| Family | Cases | Exact task failures | A single repair can restore the task | Joint repair required | Task passed with an invalid active version |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nominal | 50 | 0 | 0 | 0 | 0 |
| Isolated | 50 | 9 | 9 | 0 | 33 |
| Propagated | 50 | 31 | 31 | 0 | 19 |
| Independent | 50 | 32 | 27 | 5 | 18 |
| Corrected | 50 | 9 | 9 | 0 | 14 |
| All | 250 | 81 | 76 | 5 | 84 |

The detector exposed a decisive step in 48 of the 76 single-repair cases. The other 28 remain in the end-to-end denominator. The five joint-repair cases have a separate count because the endpoint requires an exact single step. This distinction prevents a correct injected-origin prediction from automatically counting as an explanation of final failure.

| Ranker | Correct author, out of 161 true alerts | Exact origin, out of 161 | At least one decisive top-1 hit, out of 76 eligible cases |
| --- | ---: | ---: | ---: |
| Last writer | 72 | 48 | 15 |
| Validated provenance | 82 | 60 | 15 |
| Random ancestor | 63 | 48 | 20 |
| Earliest ancestor | 76 | 55 | 15 |
| Latest ancestor | 67 | 43 | 18 |
| Highest observable out-degree | 74 | 58 | 20 |
| Highest observable centrality | 78 | 60 | 29 |
| Time only | 46 | 14 | 8 |
| Graph only | 75 | 55 | 15 |

For example, validated provenance and observable centrality each hit 60 exact origins at alert level. Their end-to-end counts of cases with a correct decisive attribution are 15 and 29. These marginal results describe the cohort. A comparative claim would require its own paired test. A decisive step here is defined relative to the particular fault removal and deterministic execution. A direct comparison with Who&When would require the corresponding annotated multi-agent logs and task conditions.

Measured runtime on Python 3.11.9 was 2.489 seconds. [Case and repair trials](repairs.jsonl) · [Per-alert rankings](alerts.csv) · [Counts by family](cohort.csv) · [Ranking results and seed-block intervals](attribution.csv) · [Metadata](metadata.json)

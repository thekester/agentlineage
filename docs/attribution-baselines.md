# Attribution ranking protocol

Use the 250 previously analyzed confirmation cases with the original 20% periodic inspection schedule and ideal validator. The labeled cohort includes 200 faulty scenarios. Treat the new comparisons as post-hoc exploratory. Each ranker sees the publication prefix through the current alert and validations returned by that point. Ranking functions receive no fault labels, payloads, future nodes or future graph edges. The truth oracle is scored separately as an upper bound after detection.

| Policy | Ranking rule |
| --- | --- |
| Random ancestor | Seeded uniform ordering of strict ancestors. |
| Earliest ancestor | Ascending publication step among strict ancestors. This reproduces the released chronological policy's first choice. |
| Latest ancestor | Descending publication step among strict ancestors. |
| Highest out-degree | Highest direct fan-out within the visible prefix. |
| Highest centrality | Highest undirected harmonic closeness in the visible induced graph of the alert and its ancestors. |
| Graph only | Greatest shortest-path distance back from the alert along dependency edges. |
| Time only | Candidates closest to the alert minus a fixed training age. Fit that age as the median nearest-origin lag of unobserved-origin true alerts from the disjoint development seeds. |
| Last writer and validated | Original single-choice policies. |
| Truth oracle | True origins rank first. The oracle can identify only faults represented by an emitted alert. |

Ancestor rankers append the alerted version as a fallback. The three graph scores break ties with a seeded permutation independent of publication order. Time only ranks all visible publication steps and breaks ties toward the more recent step. Top-1, top-3 and reciprocal rank credit any true origin. Unsuccessful and abstained rankings score zero. Distances use the minimum undirected hop distance from the first prediction to any true origin in the visible prefix. A disconnected prediction gives undefined distance. Report the distance denominator and coverage with the other scores.

Report pooled results on emitted alerts, true alerts, and true alerts with and without an observed origin. Compute paired intervals from scenario means. End-to-end results count distinct correctly attributed injected origins and include all 200 faulty scenarios in the any-origin and all-origins denominators. An undetected origin contributes no correct attribution. The scenario and origin denominators are distinct, because some scenarios have two independent faults.

```powershell
python -m experiments.attribution_baselines --output results/attribution-baselines
```

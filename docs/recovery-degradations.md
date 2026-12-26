# Why targeted recovery left more residual faults in eight cases

This retrospective case study covers all eight residual regressions from the already published 250-case comparison. In each case all eight inspections were sampled before step 20 and released together at clock 21, after the publication at that clock. Step identifiers refer to exact versions. Each full trace contains the uninterrupted record values and origin labels, all 40 publication outcomes for each policy, and all eight validation deliveries. For publications skipped by a policy, the uninterrupted value is the counterfactual payload in the plan.

| Case | Inspected steps | Positive inspections, all delivered at 21 | Invalid active versions, local → targeted | Evidence |
| --- | --- | --- | ---: | --- |
| `case-0034` | 0, 3, 5, 8, 10, 13, 15, 18 | 8, 15, 18 | 10 → 12 | [Trace](../results/factorial-recovery/degradation-cases/case-0034.json) · [Graph](../results/factorial-recovery/degradation-cases/case-0034.md) |
| `case-0042` | 1, 4, 6, 9, 11, 14, 16, 19 | 14 | 3 → 7 | [Trace](../results/factorial-recovery/degradation-cases/case-0042.json) · [Graph](../results/factorial-recovery/degradation-cases/case-0042.md) |
| `case-0116` | 2, 4, 7, 9, 12, 14, 17, 19 | 4, 9 | 7 → 8 | [Trace](../results/factorial-recovery/degradation-cases/case-0116.json) · [Graph](../results/factorial-recovery/degradation-cases/case-0116.md) |
| `case-0117` | 2, 4, 7, 9, 12, 14, 17, 19 | 2, 12, 14, 19 | 9 → 10 | [Trace](../results/factorial-recovery/degradation-cases/case-0117.json) · [Graph](../results/factorial-recovery/degradation-cases/case-0117.md) |
| `case-0145` | 0, 2, 5, 7, 10, 12, 15, 17 | 7 | 1 → 2 | [Trace](../results/factorial-recovery/degradation-cases/case-0145.json) · [Graph](../results/factorial-recovery/degradation-cases/case-0145.md) |
| `case-0146` | 0, 2, 5, 7, 10, 12, 15, 17 | 5, 15 | 0 → 1 | [Trace](../results/factorial-recovery/degradation-cases/case-0146.json) · [Graph](../results/factorial-recovery/degradation-cases/case-0146.md) |
| `case-0174` | 2, 4, 7, 9, 12, 14, 17, 19 | 14 | 7 → 12 | [Trace](../results/factorial-recovery/degradation-cases/case-0174.json) · [Graph](../results/factorial-recovery/degradation-cases/case-0174.md) |
| `case-0240` | 0, 2, 5, 7, 10, 12, 15, 17 | 15 | 0 → 1 | [Trace](../results/factorial-recovery/degradation-cases/case-0240.json) · [Graph](../results/factorial-recovery/degradation-cases/case-0240.md) |

## `case-0034` · An already-published branch remains usable

The three alerts retract steps 8, 15 and 18 in both policies. Under local stop they also halt dispatch, review and assembly. Publication 21 was admitted before intervention and carries the fault from step 2 through step 9. With the agents still active, dispatch publishes 28 and assembly publishes 31 using version 21. Both new invalid versions remain active, accounting for the two extra invalid artifacts.

## `case-0042` · The alert covers a different fault

Inspection 14 alerts on a descendant of fault 8 and locally stops the dispatch agent. Fault 17 remains in both runs. Assembly publishes its descendant 26, then dispatch continues the separate branch in the targeted arm at step 28. Step 28 becomes `lot-24` v2 and enables step 29 to supersede the clean `lot-03` v1. Steps 31 and 39 also depend on this branch. Those four active versions explain the increase from three to seven.

## `case-0116` · A clean revision offsets one of two new faults

The two positive samples at 4 and 9 both implicate publications by dispatch. The origin at step 1 has a clean v2 at step 16, while the independent branch through step 23 remains contaminated. With continued dispatch activity, step 27 uses 23 and then feeds 33. Continuation also produces the clean `lot-30` v2 at step 32, replacing the invalid v1 at step 30. Two added invalid heads and one corrected head give the net increase of one.

## `case-0117` · Retraction and continued propagation affect different branches

The alert at step 2 causes targeted recovery to retract steps 10, 15, 19 and 20 along that branch. Retraction of 10 reactivates the older invalid `lot-03` v1 at step 3. The other surviving lineage through 16 and 24 enables assembly to publish 28 and 34 and intake to publish 35, an invalid replacement for `lot-15` v1 at step 15. The active invalid head set gains 3, 28, 34 and 35 and loses 10, 15 and 20 relative to local stop.

## `case-0145` · Continued clean work enables a later independent fault

The alert at 7 locally stops dispatch. Targeted recovery also retracts descendant 14 and allows dispatch to produce the clean step 25, which enables the clean revision at step 28. Review consumes 28 at step 38, where the workload injects a new independent fault. That fault occurs after the inspection window. Local stop prevents the input chain from reaching step 38.

## `case-0146` · A stopped author would have introduced a separate fault

The alert at 5 covers the first origin and the alert at 15 covers its descendant. Local stop halts assembly and review. In the targeted arm, review consumes the clean source at step 22 and publishes step 31, the second scheduled origin. The first fault is contained in both arms. The independently injected step 31 accounts for the only residual invalid version.

## `case-0174` · A corrected source leaves older work contaminated

Inspection 14 catches a descendant of step 3 and locally halts review. Both policies later publish an independent clean revision of `lot-03` at step 24. Earlier contaminated inputs still feed assembly at step 26 and then 32. Continued review creates the invalid `lot-17` v2 at 27, replacing the clean v1, and also creates 34 from 32. The 27 branch enables 35, 36 and 39. Those five additional active heads explain the increase.

## `case-0240` · Continued clean work unlocks the second origin

Inspection 15 retracts the first origin in both arms. Local stop also halts dispatch before it produces the clean step 31. Without that publication, review cannot produce step 36 and assembly cannot reach step 38. The targeted arm preserves those independent clean steps and then publishes the second injected fault at 38, after all earlier inspections.

Across these selected cases, five regressions follow continued propagation along an existing lineage and three involve an independent origin after the inspection window. Within each agent-activity setting, descendant withdrawal reduced or held residual counts in all eight cases. The additional residual faults appear when activity continues. This interpretation describes the selected regressions under the simulated workload and common decision time.

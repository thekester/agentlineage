# R2 · Noisy validation with exact provenance

**Both prespecified decisions passed.** The owner approved [commit 9bfbf8a](https://github.com/thekester/agentlineage/commit/9bfbf8abfcfbc0bc791febebb4f6da3cf278e731) before collection. The code and [protocol](../../docs/preregistration-factorial-r2.md) ran in a clean detached worktree. The protocol records its original pending status. The [local approval record](freeze.json) and [execution metadata](metadata.json) document the subsequent freeze and start. The approval time is local evidence.

The replication uses 1,500 scenarios in 30 new seed blocks. All four policies received eight actual inspections per case and the same observation latency of two publications. The validator had a 2% false-positive and a 10% false-negative probability per inspection. There were no exclusions.

| Primary contrast | Estimate | Adjusted one-sided bound | Decision |
|---|---:|---:|---|
| Continue activity, averaged across withdrawal settings | +6.699 pp completion | Lower +5.954 pp | Above +2 pp |
| Withdraw descendants while continuing activity | −0.496 invalid active versions per case | Upper −0.410 | Below −0.10 |

The [two decisions](decisions.json) use 20,000 paired seed-block bootstrap draws with seed 213 and a Bonferroni tail of 0.025 for each directional test. The additional adjusted columns in the [effects table](effects.csv) concern exploratory within-scope comparisons. They use a different multiplicity correction.

## Descriptive follow-up

| Policy | Mean completion | Mean residual invalid | Any invalid | Fully complete and clean |
|---|---:|---:|---:|---:|
| Local | 85.68% | 1.644 | 893/1500 | 448/1500 |
| Local + descendants | 85.13% | 1.280 | 776/1500 | 454/1500 |
| Withdraw only | 92.32% | 1.909 | 915/1500 | 556/1500 |
| Targeted | 91.89% | 1.413 | 800/1500 | 586/1500 |

The last two columns are exploratory. Full completion requires all deliverables under the simulator's contract. A scenario can finish all deliverables and retain invalid versions elsewhere. Targeted recorded more fully clean completions than local with descendants, while local with descendants left fewer scenarios with any invalid version. This benchmark uses exact lineage and a synthetic generator. R2 does not test missing edges, model-generated failures or different workflow families. Separate cohorts prevent a paired estimate of the effect of adding validator noise.

[All cases](scenarios.csv) · [Policy means](policy_means.csv) · [Pairwise outcomes](directions.csv) · [Degradation index](degradation_index.csv)

## Verification

Run `python scripts/verify_r2.py` from the AgentLineage root. This standalone CSV calculation checks complete pairing and cost, reconstructs the two intervals and counts the last two columns. It does not collect scenarios. For exact regeneration, the original command below requires a separate clean checkout of the full approved commit and a fresh destination. Regeneration is a reproduction on already observed seeds.

```powershell
python -m experiments.factorial_replication_r2 --freeze-commit 9bfbf8abfcfbc0bc791febebb4f6da3cf278e731 --output results/reproduced-r2
```

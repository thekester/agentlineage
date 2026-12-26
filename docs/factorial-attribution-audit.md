# Factorial recovery and attribution audit

## Repository state before the audit

The audit started from release commit `10f9707d5fc94712708c1d318402e35719d47556` with follow-up code and artifacts already present in the working tree. The 2×2 simulator, the first retrospective replay, the six requested attribution baselines, and an earlier prospective perfect-validator replication already existed. Their result directories remain historical artifacts. The immutable v0.1 baseline remains `d7f4d65209ddf0943db76c887951a218cfb714de`.

The original retrospective aggregator relied on row order and could omit a complete scenario contrast when one value was absent. Its uncertainty was unadjusted, and trace selection covered only targeted-versus-local increases in residual invalid versions. The existing attribution evaluation separated rankers and the oracle but reported end-to-end coverage mostly as aggregate counts. This audit strengthens the paired input checks, exposes every loss and missed origin, and records the new outputs separately.

## Exploratory analysis fixed before rerunning

**Recovery.** Reuse the 250 previously analyzed cases, eight periodic first-half inspections, perfect sign validation, two-publication validation latency and the shared decision clock. Every arm retracts the alerted artifact version. Stop the author of the alerted version in the two stop cells. Retract available, already-produced descendants in the two descendant-withdrawal cells. Verify the complete outcome and journal against the named legacy policies, compare both legacy arms with the archived release metrics, and assert equality of `(clock, inspected_step, alert)` across all four factorial arms. The schedule and execution semantics are described in the [original protocol](factorial-recovery.md).

The pairing key is the scenario ID, with exactly one row per arm. Family, seed and fault applicability must agree across the four rows. Missing or nonfinite outcomes fail the analysis. Recovery success is undefined for the nominal cases without injected faults. Ineligible counts are exported for that endpoint. Form both main effects, their interaction, four simple effects, and targeted minus local within each complete scenario before grouping. The ordinary 95% interval resamples whole seed blocks. The adjusted two-sided interval uses Bonferroni across the estimable metric-by-contrast cells within each reporting scope, with a separate adjustment per family and for the pooled cohort. Family rows describe effects within the specified family. The five historical seed blocks limit the precision of the tail bounds.

Compute wins, ties and losses for each of the six policy pairs and five outcomes, pooled and within family. Pair orientation follows the cell order local, local with descendants, withdraw only, targeted. The later arm is the candidate. A smaller inspection count, residual invalid count or valid-work loss is preferable. Larger task completion and recovery success are preferable. A trace is exported for every case with any loss by this definition, even when it improves another outcome. The index lists all losing endpoints and pairs with the corresponding journal.

**Attribution.** Reuse the existing 20% periodic detector, perfect validator and the previously fixed time-only fitting procedure on the disjoint development seed set. A strict eligible ancestor is any earlier visible version reachable from the alert by dependency edges. Ancestor rankers place the alert itself last as a fallback. The time-only ranker considers all visible times. All non-oracles receive the same immutable prefix and returned validations. Generate their rankings before the evaluator joins labels. The truth oracle uses only origins represented by a true alert, which bounds what the detector exposed. [Scoring definitions and rankers](attribution-baselines.md)

For end-to-end top-1 and top-3 recovery, count each injected origin at most once per case. The denominators include undetected origins. Report both the count of faulty scenarios without a true alert and whether any or all injected origins were attributed on top one. Include every family and retain nominal rows with undefined rates when a denominator is zero. For the paired attribution intervals, average within each scenario, resample entire seed blocks, and use Bonferroni across the eight comparator contrasts within each endpoint.

## Reproduce the exploratory audit

Run with Python 3.11 or newer from the repository root. Choose new output paths for every rerun.

```powershell
python -m unittest discover -s tests -v
python -m experiments.factorial_recovery --output results/factorial-recovery-audit
python -m experiments.attribution_baselines --output results/attribution-baselines-audit
```

Recovery exports `scenarios.csv`, `effects.csv`, `policy_means.csv`, `directions.csv`, `degradation_index.csv` and complete per-case JSON traces. Attribution exports `alerts.csv`, `scenarios.csv`, `origins.csv`, `ranking_summary.csv`, `end_to_end.csv` and `paired_differences.csv`. Each run writes `metadata.json` with configuration, sample counts and wall-clock time.

The [next prospective protocol](preregistration-factorial-r2.md) is a separate, unexecuted specification. The historical perfect-validator prospective study has its own [protocol](preregistration-factorial.md) and [results](../results/factorial-preregistered/REPORT.md).

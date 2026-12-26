# Preregistration · AgentLineage factorial recovery replication

This protocol is the prospective replication of the two exploratory recovery mechanisms. Publish this document, the frozen code and its tests on `research/factorial-preregistration` before generating any case in the new cohort. Record the branch head and GitHub response date as a publication receipt. The next commit on that branch contains the outcomes and interpretation. The earlier cohort and its exploratory estimates are outside this run.

## Hypotheses, sample and exclusions

Use the unmodified synthetic scenario generator for exactly **1,500 scenarios**. Use **30 new seed blocks**, integers **42001 through 42030**, with ten cases in each of the five existing scenario families per seed. Run all four factorial policies on every case for **6,000 policy outcomes**. The seed block is the primary resampling unit and each block has the same family mix. The workload keeps the same inventory generator and perfect sign validator. It tests new generated cases within this setting.

Each policy performs exactly eight periodic inspections from the first half of a 40-publication plan. Validation has two steps of latency. At clock 21, the common deferred decision applies the eight validation outcomes after that clock's publication. All four policies retract the alerted version. Agent stopping and retraction of already published descendants are independent factors with the same definitions as the [released protocol](protocol.md).

Include every scheduled case in both primary endpoints. Stop the analysis if a case is missing, a policy fails, or the realized cost differs from eight in any arm. Correct execution errors at the original design and record them. The protocol allows no post hoc case exclusions, seed replacement, early stopping or sample extension. Rates of complete recovery reported descriptively use faulty scenarios as their denominator.

## Primary decisions

Cell notation is `Y00` for local, `Y01` for local with descendants removed, `Y10` for withdraw-only, and `Y11` for targeted. Compute contrasts within scenario and then average across all cases. For each endpoint draw 20,000 bootstrap samples of the 30 complete seed blocks, with replacement. Keep every within-seed family and all within-case pairings together. Use a fixed resampling seed of 213 and a one-sided Bonferroni tail of 0.025 per endpoint for familywise alpha 0.05. Bounds use the percentile nearest index defined by the code. A bound equal to the threshold does not pass.

| Hypothesis | Frozen metric and contrast | Decision criterion |
| --- | --- | --- |
| Agent continuation improves task completion. | Completion-rate continuation main effect `((Y10−Y00) + (Y11−Y01))/2`. | Adjusted lower bound greater than **+0.02** in completion fraction. |
| Descendant retraction reduces invalid heads while agents continue. | Residual invalid active versions per scenario, `Y11−Y10`. | Adjusted upper bound below **−0.10** invalid versions per scenario. |

All other contrasts and outcomes, including the interaction, inspections, valid work lost and complete recovery, are descriptive. Two successful primary decisions replicate the two prior directional observations under this simulator and the declared margins. Report a missed threshold as inconclusive unless the adjusted bound in the opposite direction supports an incompatible result. The sample size is a fixed resource and coverage choice made before running. A larger bootstrap count does not create independent units.

## Execution after publication

Run the published protocol commit in a clean checkout, then use a new artifact directory.

```powershell
python -m experiments.factorial_replication --receipt <local-publication-receipt.json> --output results/factorial-preregistered
```

The receipt contains `repository`, `branch`, `commit`, and the UTC GitHub observation time. Archive it with exact decisions, metadata, primary seed means and all scenario outcomes in the results commit.

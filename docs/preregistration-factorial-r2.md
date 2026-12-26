# Reserved protocol for factorial recovery with noisy validation

**Status · Awaiting the study owner's explicit freeze and commit.** This is the complete proposed specification for a new replication. It does not authorize generating the reserved cohort. The earlier prospective replication with a perfect validator remains a separate experiment.

## Population and assigned conditions

- Use only seeds **43101 through 43130**, with exactly ten cases per seed and each of the five existing scenario families. The target is 1,500 scenarios, 30 independent generator seed blocks, and 6,000 scenario-policy outcomes. The generator and provenance observable to the monitor remain the same as in the earlier perfect-validator experiment. This study varies validator reliability. It leaves transfer to different workflow families outside its scope.
- Use independent per-inspection sign-validator error probabilities of **0.02 false positive** and **0.10 false negative**. The simulator derives the draw from the scenario key and inspected publication. Use the same eight first-half periodic slots, same draws and observations in every arm, same two-publication validation latency, and shared barrier at clock 21 of each 40-publication plan. Apply the queued validations in inspection order after publication at that clock.
- Always retract the alerted version if still available. Assign every case to all four combinations of stopping its author and withdrawing its already-produced descendants. Use complete lineage for descendant withdrawal. Verify equality of inspection counts, inspection steps, observation times, and alert results across arms. Verify exact outcome and journal equality with the original named local and targeted policies.
- Include every case in both primary endpoints. A missing case, duplicate or unpaired arm, nonfinite primary metric, changed inspection count, or disagreement about seed, family or eligibility stops the analysis. Record execution defects and rerun the same design after a documented correction. No case exclusions, seed replacement, early stopping, or sample extension are planned. Secondary recovery success is applicable only to cases with at least one injected fault.

## Frozen primary decisions

| Hypothesis | Paired contrast per scenario | Required bound |
| --- | --- | --- |
| Agent continuation improves completion under noisy validation. | Mean of the continuation effect with and without descendant withdrawal, on `task_completion_rate`. | Adjusted lower bound greater than **+0.02** completion fraction. |
| Descendant withdrawal reduces the residual risk when agents continue under noisy validation. | `targeted − withdraw_only` on `remaining_invalid_artifacts`. | Adjusted upper bound below **−0.10** invalid active versions per scenario. |

Average scenario contrasts over the 1,500 equally weighted cases. Resample 30 complete seed blocks with replacement using 20,000 draws and bootstrap seed 213. Preserve the family mix and policy pairing within a seed. Use the percentile endpoints with the nearest index defined by the implementation. Use a one-sided Bonferroni tail of 0.025 for each of the two decisions. Equality at a margin fails the declared criterion. A threshold that is missed leaves that prespecified directional claim unresolved unless the corresponding adjusted opposite bound supports an incompatible result.

Report the four policy means, both main effects, interaction, simple effects and targeted-minus-local for every outcome and family. Show ordinary 95% intervals and the exploratory within-scope Bonferroni intervals separately from the two prospective decisions. Publish scenario outcomes, all six comparisons' wins, ties and losses, and all degradation traces indexed by outcome and pair. Report actual inspections, completion, invalid active versions, valid work lost, and recovery success. Attribution comparisons on the historical cohort are exploratory and outside the reserved run.

## Execution after explicit approval

The study owner explicitly freezes the protocol and source code in a Git commit and records the full approved hash. The runner requires that exact hash as an argument and checks that the tracked protocol and executable source match the committed versions. Publish the protocol commit before collection when using a public preregistration. Publish the resulting artifacts in a later results commit. Use a new directory for the run.

```powershell
python -m experiments.factorial_replication_r2 --freeze-commit <FULL_APPROVED_COMMIT> --output results/factorial-replication-r2
```

The reserved seeds were excluded from the exploratory analysis. Tests use mocked approval records and exercise the simulation only on development seeds.

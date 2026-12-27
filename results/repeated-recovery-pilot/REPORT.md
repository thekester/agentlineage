# How often does a clean result repeat?

**Exploratory analysis of the five-publication pilot.** Two primary tasks per environment, two local models and three trials give 24 uninterrupted traces. Four policies replay each trace. Only one primary task per environment has interactive continuations. All 168 recorded outcomes were checked against the journal before scoring. The larger panel is a separate collection.

On the CSV pilot with Qwen2.5 1.5B and targeted offline recovery, the second task finished both deliverables in **three of three** trials. Only **one of three** also left no invalid active publication. The first task finished cleanly once. Thus four of six trials finished both deliverables, two of six finished cleanly, and neither task finished cleanly on every trial. No tested offline policy achieved three clean completions on the same task in this small panel. The same traces contribute to several policies.

[Individual results](tasks.csv) · [Task averages](summary.csv) · [Recorded outcomes](../model-recovery-panel/outcomes.csv)

## How the papers affect this analysis

- [τ-bench, pp. 4–5](https://arxiv.org/pdf/2406.12045v1#page=4) motivates reliability across attempts. For each task pair with s successes in n trials, the fraction of subsets of k trials in which every attempt succeeds is C(s,k)/C(n,k). Average across task pairs within model, environment, policy and execution mode. Report every k from one through three. The observations share fixtures, seeds and intervention prefixes. Interpret these as empirical fractions.
- [AgentDojo, §3](https://arxiv.org/pdf/2406.13352v3#page=5) motivates checking final state and task utility separately. Here the two endpoints require both active deliverables to match the reference, with an additional zero-invalid requirement for clean completion. This is a deterministic contract without adversarial injections.
- [AgentBench, p. 4](https://arxiv.org/pdf/2308.03688v3#page=4) distinguishes response failures. The source journal records the status of each actual request and identifies suppressed publications. A suppressed stage can affect completion without a new model call.
- [Who&When, p. 3](https://arxiv.org/pdf/2505.00212v3#page=3) motivates distinguishing an incorrect action from a decisive error. Policy replay does not perform a separate counterfactual correction of each action.
- [MAST, Fig. 1](https://arxiv.org/pdf/2503.13657v3#page=2) distinguishes verification and coordination failures. A residual artifact alone cannot identify either mechanism. The [R2 experiment](../factorial-replication-r2/REPORT.md) instead controls validator errors in the simulator.

## Reproduction

```powershell
python -m experiments.repeated_recovery --source results/model-recovery-panel --output results/reproduced-repeated-recovery
```

For the 50-task collection, use the completed and verified `results/full-recovery` archive as source and a fresh destination. Keep the two interactive tasks per environment separate from the entire offline cohort.

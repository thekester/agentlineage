# Held-out confirmation protocol

This plan reserves seeds 503, 547, 593, 641, and 691. The audit runs use separate seeds. The plan applies to the frozen policies and generator described in the [original protocol](protocol.md) and the [audit experiment plan](audit-protocol.md).

## Primary comparisons

1. **Attribution with unavailable origins.** Compare chronological provenance with validated provenance on true alerts for which no origin has been flagged by the alert. Use the 20% periodic schedule and the 250-case generator with 50 cases per family. Average the exact-version score across scenarios that contribute at least one such alert. The predeclared directional claim is that chronological provenance scores higher under this availability condition. Report coverage and the observed-origin oracle alongside it. First-alert equality between the last writer and validated provenance follows from the policy definitions and is a check on the harness.
2. **Recovery after eight matched inspections.** Compare targeted recovery with local stop on the same 250 cases. Use the shared decision barrier after the first-half inspections. The predeclared success criteria are a positive completion difference and a remaining-invalid-artifact difference below +0.10 per scenario. The margin is an absolute numerical threshold in this simulator.

Use the paired scenario differences and the existing stratified percentile bootstrap with 10,000 draws. Evaluate each of the three directional bounds at a one-sided familywise level of 5% using a Bonferroni tail probability of 0.05/3. Present effect estimates and both the ordinary 95% intervals and the predeclared adjusted bounds. Preserve all trials and exclusions. Cases without a true alert in the specified attribution stratum do not contribute to that metric. Every scenario contributes to the matched-cost recovery outcomes.

## Execution

```powershell
python -m agentlineage --seeds 503 547 593 641 691 --attribution-only --bootstrap 10000 --output results/confirmation-r1/confirm-attribution
python -m agentlineage.sensitivity --seeds 503 547 593 641 691 --matched-recovery-only --output results/confirmation-r1/confirm-recovery
python -m agentlineage.confirmation --attribution results/confirmation-r1/confirm-attribution --recovery results/confirmation-r1/confirm-recovery --output results/confirmation-r1/decisions.json
```

Use the frozen baseline definitions and retain the metadata, alert-level table, recovery rows, and evaluator output. The runner restricts evaluation to the 20% attribution benchmark and the eight-inspection recovery comparison. The prompt study and topology comparisons remain exploratory. The confirmation seeds are reserved for these tests. The [first confirmatory run](../results/confirmation-r1/REPORT.md) records the estimates, adjusted bounds and timing.

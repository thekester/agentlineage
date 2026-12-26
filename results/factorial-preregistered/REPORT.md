# Preregistered factorial recovery replication

**Classification · `CONFIRMATORY` protocol and `REPLICATED` results within the synthetic generator.** The protocol and code were published in commit `a615a5e7c100babfad0e50d00b30ee42e128bc54`. GitHub recorded its push-triggered workflow at 21:05:32 UTC on 26 December 2026. A remote ref check observed that commit at 21:06:51 UTC. The locked run began at 21:07:07.938643 UTC. [Preregistration commit](https://github.com/thekester/agentlineage/commit/a615a5e7c100babfad0e50d00b30ee42e128bc54) · [GitHub workflow timestamp](https://github.com/thekester/agentlineage/actions/runs/52008567149) · [Publication receipt](publication_receipt.json)

The run included 1,500 fresh scenarios in 30 complete seed blocks. Each block contained ten cases from each of five families. The four policies produced 6,000 outcomes at exactly eight realized inspections each. No scenarios were excluded. The common delayed intervention and perfect validator were identical across policies.

| Prespecified endpoint | Paired estimate [95% interval] | Adjusted one-sided bound | Decision |
| --- | ---: | ---: | --- |
| Agent continuation main effect on task completion | +5.97 pp [+5.23, +6.75] | Lower +5.23 pp | Exceeds +2.00 pp |
| Descendant retraction effect on residual invalid versions while agents continue | −0.595 [−0.713, −0.500] per scenario | Upper −0.500 | Below −0.100 |

Both primary endpoints met the declared thresholds with 20,000 paired bootstraps of the 30 complete seed blocks. The adjusted bounds use the declared one-sided Bonferroni tail of 0.025. Additional contrasts are descriptive. The result replicates the two directional observations on new draws from the same controlled generator, with the same shared inspection and intervention design. [Machine-readable decisions](decisions.json) · [Seed means](primary_seed_means.csv) · [Scenario outcomes](scenario_outcomes.csv) · [Run metadata](metadata.json)

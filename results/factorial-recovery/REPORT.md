# Recovery mechanism ablation

This exploratory 2×2 replay used 250 published cases and eight actual inspections per case and policy. All 500 local and targeted rows match the v0.2.0 results on the five recovery outcomes. Each intervention retracts the alerted version. Agent stopping and withdrawal of already-published descendants vary independently. [Protocol](../../docs/factorial-recovery.md) · [Run metadata](metadata.json)

| Policy | Stops agent | Withdraws descendants | Task completion | Residual invalid versions per case |
| --- | --- | --- | ---: | ---: |
| Local | Yes | No | 85.69% | 1.852 |
| Local with descendants | Yes | Yes | 86.25% | 1.368 |
| Withdraw only | No | No | 91.63% | 2.040 |
| Targeted | No | Yes | 92.33% | 1.440 |

| Paired effect | Completion change, pp [95% interval] | Residual change, versions per case [95% interval] |
| --- | ---: | ---: |
| Continue the agent, averaged across withdrawal settings | +6.01 [4.50, 7.61] | +0.130 [0.060, 0.212] |
| Withdraw descendants, averaged across activity settings | +0.63 [0.27, 1.04] | −0.542 [−0.754, −0.354] |
| Interaction, extra descendant effect when agents continue | +0.15 [0.00, 0.37] | −0.116 [−0.228, −0.032] |
| Continue the agent without descendant withdrawal | +5.93 [4.43, 7.55] | +0.188 [0.084, 0.312] |
| Withdraw descendants while the agent continues | +0.71 [0.29, 1.15] | −0.600 [−0.852, −0.380] |
| Withdraw descendants while the agent is stopped | +0.56 [0.21, 0.96] | −0.484 [−0.664, −0.324] |

Changing continuation first accounts for 89.4% of the original 6.64-point completion difference in that ordered decomposition. At fixed continuation, withdrawing descendants reduces residual invalid versions from 2.040 to 1.440, a 29.4% reduction. The paired intervals use 10,000 scenario bootstraps stratified by family. They are descriptive and unadjusted for the exploratory endpoints.

| Family | Targeted minus local completion, pp | Targeted minus local residual invalid versions |
| --- | ---: | ---: |
| Corrected | +8.27 | −0.40 |
| Independent | +13.67 | −0.70 |
| Isolated | +0.67 | 0 |
| Nominal | 0 | 0 |
| Propagated | +10.60 | −0.96 |

Task completion improved in 54 cases, tied in 195 and declined in one. Residual invalid counts fell in 37 cases, held in 205 and rose in eight. [Scenario measurements](scenarios.csv) · [All effects and confidence intervals](effects.csv) · [Direction counts](directions.csv) · [Eight-case trace analysis](../../docs/recovery-degradations.md)

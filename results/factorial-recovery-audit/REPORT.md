# Exploratory factorial recovery audit

The audit replayed 250 previously analyzed scenarios in five seed blocks and five scenario families. The four cells produced 1,000 outcomes at exactly eight realized inspections each. All decisions shared the inspection schedule, validation results, two-publication validation latency and decision clock. Across 500 local and targeted comparisons, the named policies and their factorial cells produced identical complete outcomes and journals. All 500 archived rows also agree on the exported recovery metrics. [Protocol](../../docs/factorial-attribution-audit.md) · [Run metadata](metadata.json)

| Paired effect | Outcome | Estimate | Ordinary 95% interval | Within-scope Bonferroni interval |
| --- | --- | ---: | ---: | ---: |
| Continue the agent, averaged across withdrawal settings | Task completion, pp | +6.01 | [+4.53, +8.05] | [+4.39, +9.14] |
| Continue the agent, averaged across withdrawal settings | Residual invalid versions per case | +0.130 | [+0.050, +0.210] | [+0.008, +0.220] |
| Continue the agent, averaged across withdrawal settings | Valid work lost per case | −2.676 | [−3.200, −2.132] | [−3.452, −1.908] |
| Withdraw descendants, averaged across continuation settings | Task completion, pp | +0.63 | [+0.30, +0.87] | [+0.13, +0.97] |
| Withdraw descendants, averaged across continuation settings | Residual invalid versions per case | −0.542 | [−0.722, −0.332] | [−0.776, −0.224] |
| Withdraw descendants, averaged across continuation settings | Recovery success, pp | +11.50 | [+6.25, +16.75] | [+5.25, +19.50] |
| Withdraw descendants while the agent continues | Residual invalid versions per case | −0.600 | [−0.804, −0.364] | [−0.892, −0.244] |
| Interaction, extra descendant effect when agents continue | Residual invalid versions per case | −0.116 | [−0.208, −0.024] | [−0.248, 0.000] |

Continuation preserves valid work and raises completion while leaving more invalid versions available when averaged over the two withdrawal settings. Descendant withdrawal reduces the residual burden and improves complete recovery. The residual interaction reaches zero after adjustment, leaving its direction inconclusive under this procedure. The intervals use 10,000 resamples of five complete seed blocks. The adjustment covers 40 metric-by-contrast cells in the pooled scope. It applies within each scope, with fewer estimable rows for nominal recovery success. The small number of seed blocks and the fixed scenario generator limit interpretation of both kinds of uncertainty.

## Targeted minus local by scenario family

| Family | Scenarios | Completion, pp | Invalid versions per case | Valid work lost per case | Complete recovery, pp |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nominal | 50 | 0.00 | 0.000 | 0.000 | Inapplicable |
| Isolated | 50 | +0.67 | 0.000 | −0.640 | 0.00 |
| Propagated | 50 | +10.60 | −0.960 | −3.900 | +20.00 |
| Independent | 50 | +13.67 | −0.700 | −4.680 | +6.00 |
| Corrected | 50 | +8.27 | −0.400 | −4.160 | +20.00 |
| All | 250 | +6.64 | −0.412 | −2.676 | +11.50 |

Complete recovery uses the 200 faulty scenarios. Targeted versus local won, tied and lost in **54/195/1** cases for completion, **37/205/8** for residual invalid versions, **81/169/0** for valid work lost, and **25/173/2** for complete recovery. Inspection counts tied on all 250 cases. Across all six oriented policy pairs, 122 losing pair–outcome observations occur in 43 distinct scenarios. Each indexed case includes the full plan, shared observations, and journals from all four cells.

The run used Python 3.11.9 and took 8.952 measured seconds including exports before the final metadata write. [All paired effects by family](effects.csv) · [Policy means](policy_means.csv) · [All wins, ties and losses](directions.csv) · [Scenario rows](scenarios.csv) · [Degradation trace index](degradation_index.csv)

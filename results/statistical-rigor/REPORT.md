# Resampling sensitivity on the existing AgentLineage cohorts

These are retrospective analyses of the published 250-case cohort and its exploratory factorial reanalysis. The original stratified scenario bootstrap resamples paired scenario contrasts within each family. The seed bootstrap samples whole seeds with replacement and retains all eligible cases in a seed. The family bootstrap samples whole families and allows the family mix to vary. All three methods target the same eligible-scenario average. Leave-one-block rows show the effect of deleting each seed or family. These analyses are separate from the [fresh preregistered replication](../factorial-preregistered/REPORT.md).

| Comparison | Paired estimate | Original scenario 95% interval | Seed-block 95% interval | Family-block 95% interval |
| --- | ---: | ---: | ---: | ---: |
| Chronological minus validated, unobserved-origin attribution | +32.36 pp | [+20.85, +44.15] | [+21.18, +46.55] | [+25.00, +50.00] |
| Targeted minus local, completion | +6.64 pp | [+5.04, +8.35] | [+5.04, +8.75] | [+1.92, +11.36] |
| Targeted minus local, invalid residual per case | −0.412 | [−0.604, −0.240] | [−0.596, −0.228] | [−0.744, −0.080] |
| Factorial continuation main effect, completion | +6.01 pp | [+4.50, +7.61] | [+4.53, +8.05] | [+1.89, +10.13] |
| Factorial descendant withdrawal while continuing, invalid residual per case | −0.600 | [−0.852, −0.380] | [−0.804, −0.364] | [−1.036, −0.164] |
| Factorial interaction, invalid residual per case | −0.116 | [−0.228, −0.032] | [−0.208, −0.024] | [−0.224, −0.020] |

All three historical decision rules still pass with the original margins and 0.05/3 one-sided tail under the alternative resampling units. The family bootstrap substantially widens the recovery intervals. It uses five families for the recovery outputs and only three eligible families for the 53-case attribution endpoint. All historical seed intervals use five seed blocks. Treat those intervals as sensitivity checks with few blocks. The new replication evaluates the two recovery mechanisms on 30 independent generator seed blocks under a protocol publicly observed before execution.

```powershell
python -m experiments.cluster_sensitivity --output results/statistical-rigor-reproduction
```

[Intervals and historical decision bounds](intervals.csv) · [Block means](block_means.csv) · [Leave-one-block sensitivity](leave_one_out.csv) · [Input scopes](metadata.json)

# Resampling sensitivity of the prospective replication

This retrospective analysis keeps both frozen mechanism contrasts and the same 1,500 scenarios. It resamples paired contrasts in three ways. The preregistered method samples 30 seed blocks. The alternative methods sample all five scenario families as blocks or sample scenarios within each family. Each interval below uses 20,000 draws and the original Bonferroni tail of 0.025 for its decision bound. The alternative analyses are exploratory. [Published protocol](https://github.com/thekester/agentlineage/blob/a615a5e7c100babfad0e50d00b30ee42e128bc54/docs/preregistration-factorial.md), [original results](../factorial-preregistered/REPORT.md)

| Endpoint | Point estimate | Scenario interval | Seed interval | Family interval | Frozen margin |
| --- | ---: | ---: | ---: | ---: | ---: |
| Continuation, completion gain (pp) | +5.97 | [+5.36, +6.59] | [+5.23, +6.75] | [+2.10, +9.58] | Lower bound > +2.00 |
| Descendant retraction while agents continue, residual invalid versions per case | −0.595 | [−0.687, −0.507] | [−0.713, −0.500] | [−1.033, −0.158] | Upper bound < −0.100 |

Both decision bounds clear the thresholds under each resampling scheme. The family-block lower bound for completion clears its margin by 0.10 percentage point. With one family omitted, the completion estimate ranges from +4.86 to +7.46 points and the residual contrast from −0.744 to −0.411 invalid versions per case. The family intervals depend on only five blocks, representing the simulator's existing family mix. An evaluation on new scenario families would test transfer beyond that mix. [Intervals](intervals.csv), [leave-one-block contrasts](leave_one_out.csv), [block means](block_means.csv), [settings](metadata.json)

```powershell
python -m experiments.cluster_sensitivity --replication --bootstrap 20000 --output results/statistical-rigor-replication-reproduction
```

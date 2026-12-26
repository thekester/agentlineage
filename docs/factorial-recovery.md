# Factorial recovery protocol

This experiment reuses the 250 published confirmation cases at eight realized inspections. Its results are exploratory because the original contrast was already observed. The released results serve as a parity check for the local and targeted cells. The four policies share the same graph, injected faults, inspection slots, perfect validator and first-half decision barrier. All retract an alerted version.

| Policy | Stop the alerted version's author | Withdraw its already-published dependent versions |
| --- | --- | --- |
| Local | Yes | No |
| Local with descendants | Yes | Yes |
| Withdraw only | No | No |
| Targeted | No | Yes |

At the decision clock the simulator first admits the scheduled publication, then applies the pending validation results in inspection order. Withdrawing a version prevents future publications that require that exact version. Agent stopping also prevents that author's independent future work. The monitor uses the full declared provenance in this experiment, with no access to injected origin labels. An independently produced revision may remain active when an earlier version of its artifact is withdrawn.

Let `Y00` denote local stop, `Y01` local with descendant withdrawal, `Y10` withdraw only and `Y11` targeted. The continuation effect averages `Y10−Y00` and `Y11−Y01`. The descendant effect averages `Y01−Y00` and `Y11−Y10`. Their interaction is the difference of these last two descendant contrasts. These quantities are computed within case before aggregation. Separate simple effects and the original joint contrast quantify the observed trade-off. Percentile intervals resample paired cases within family with 10,000 draws. Intervals are descriptive and unadjusted across the endpoints and families.

Report actual inspection count, valid publications lost, residual invalid versions, task completion and complete recovery. Complete recovery conditions on scenarios with at least one injected fault. For the qualitative study, select every case in which targeted recovery leaves strictly more invalid active versions than local stop. Preserve all four event journals, the full plan, publication outcomes, exact versions and inspection results for each case. The hand analysis then explains the observed differences.

```powershell
python -m experiments.factorial_recovery --output results/factorial-recovery
```

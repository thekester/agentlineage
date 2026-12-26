# Scientific methodology for AgentLineage

This guide applies five research papers to the design, reporting, and review of AgentLineage experiments. Each experiment states the population it covers, the information available at decision time, and the units that support its uncertainty interval.

## From the literature to the benchmark

| Source | Application to AgentLineage |
| --- | --- |
| Raff, independent reproducibility | Raff attempted 255 implementations from written descriptions and reported 162 successes under the study's criteria. Publish enough scenario, policy and scoring detail for a reader to reconstruct a worked example. Record whether a check reran the original code, reconstructed a calculation independently, or evaluated a frozen method on fresh cases. [§2](https://arxiv.org/pdf/1909.06674v1#page=2) |
| Bouthillier et al., benchmark variance | Distinguish generator seed, scenario family, topology, fault placement, validator behavior, and, for local models, fixture and decoding. Mark fixed, crossed or sampled factors. Pair policies on the planned case and shared exogenous draws while allowing interventions to change their realized histories. A claim about a tuned prompt or policy needs to specify which selection procedure is included and which examples were used. [§§2, 3.2 and 5](https://arxiv.org/pdf/2103.03098v1#page=6) |
| Agarwal et al., few-run uncertainty | Calculate effects within cases and resample whole seed blocks when cases share a seed. Figure 6 shows undercoverage with three runs in its Atari analysis. Report seed and family counts, the effect of leaving each block out, and per-family estimates. A profile of completion or residual-error thresholds may supplement the fixed endpoints. Label any bands as pointwise and retain the original primary estimand. [§§4.1–4.3 and Figure 6](https://arxiv.org/pdf/2108.13264v4#page=6) |
| Dehghani et al., benchmark selection | Freeze workflow mix, weights and inspection budgets for the primary comparison. Report per-family and per-topology effects with their denominators. A balanced aggregate applies to that mix. A comparison that emphasizes a different family mix estimates a different quantity. [§§3 and 7](https://arxiv.org/pdf/2107.07002v1#page=6) |
| Kapoor and Narayanan, leakage | Document split separation, legitimate decision-time inputs, and the intended test population. Record when parent IDs and inspection results first become available. Join hidden fault labels after policy execution for scoring. Keep the offline full-graph condition and the observed-origin oracle identifiable as references with their declared access. Document shared fixture templates and keep them together when the claim concerns unseen workflows. [§§2.4, 3.2 and Appendix A](https://arxiv.org/pdf/2207.07048v1#page=7) |

## What the existing measurements cover

- **Archived reproduction.** The immutable baseline can be rerun and compared with saved outputs. A protocol-led, independent reimplementation of a case would test whether the written specification alone is sufficient. [Reproduction notes](reproducibility.md)
- **Historical sensitivity.** The retrospective analysis compares case-level, seed-block, and family-block resampling while preserving policy pairing. The historical seed analysis has five blocks. Some endpoints have even fewer eligible families. Report those intervals as sensitivity checks. [Resampling report](../results/statistical-rigor/REPORT.md)
- **Prospective recovery.** The factorial replication ran 1,500 scenarios in 30 seed blocks. Each block contains the same five families, and each scenario is evaluated under all four policies at eight realized inspections. The resulting uncertainty covers new draws under the existing generator and fixed family mix. Inference about a new workflow family would require holding out or adding genuinely different families. [Preregistered design](preregistration-factorial.md) · [Results and timestamps](../results/factorial-preregistered/REPORT.md)

## Worked review of the benchmark mix

Recompute the continuation effect from the four recorded policy outcomes for each case. Each pair uses eight realized inspections and the same scenario. The main effect averages the completion differences with and without descendant withdrawal. The fixed mix contains 300 cases per family, distributed across 30 seed blocks.

| Family | Paired cases | Completion effect of continuation |
| --- | ---: | ---: |
| Corrected | 300 | +8.94 pp |
| Independent | 300 | +9.06 pp |
| Isolated | 300 | +1.44 pp |
| Nominal | 300 | 0.00 pp |
| Propagated | 300 | +10.41 pp |
| Frozen mix | 1,500 | +5.97 pp |

The aggregate effect is the preregistered endpoint. The family-specific breakdown is `EXPLORATORY` and shows why a report should give the benchmark mix. The +2.00 pp practical margin applies to the pooled continuation endpoint. A claim about a new family needs separate evaluation. The five-family bootstrap is a sensitivity check on the existing mix and the 30-seed bootstrap is the preregistered interval. The CSV calculation independently checks the endpoint arithmetic, pairing and realized budget using exported outcomes. [Recorded outcomes](../results/factorial-preregistered/scenario_outcomes.csv), [Frozen decision](../results/factorial-preregistered/REPORT.md), [Family sensitivity](../results/statistical-rigor-replication/REPORT.md)

Run the following from the repository root.

```powershell
@'
import csv
from collections import Counter, defaultdict
from statistics import mean

cells = defaultdict(dict)
with open('results/factorial-preregistered/scenario_outcomes.csv', newline='', encoding='utf-8') as fp:
    for row in csv.DictReader(fp):
        key = (row['seed'], row['family'], row['case'])
        assert int(row['inspections']) == 8 and row['policy'] not in cells[key]
        cells[key][row['policy']] = float(row['task_completion_rate'])
assert len(cells) == 1500
seed_family = Counter((seed, family) for seed, family, _ in cells)
assert len(seed_family) == 150 and set(seed_family.values()) == {10}
by_family = defaultdict(list)
for (_, family, _), case in cells.items():
    assert set(case) == {'local', 'local_with_descendants', 'withdraw_only', 'targeted'}
    continued = case['withdraw_only'] - case['local']
    continued_with_withdrawal = case['targeted'] - case['local_with_descendants']
    by_family[family].append((continued + continued_with_withdrawal) / 2)
for family, effects in sorted(by_family.items()):
    print(f'{family:12} {len(effects):3} {100 * mean(effects):+6.2f} pp')
print('all', len(cells), f'{100 * mean(x for effects in by_family.values() for x in effects):+.2f} pp')
'@ | python -
```

## Record for the next experiment

Both projects use the same review questions. Fill the record before the reserved run and attach the evidence after execution.

| Record field | What to specify |
| --- | --- |
| Claim and population | Generalization target, primary contrast, metric, weights and practical margin. |
| Inputs and split | Allowed observations and when they become available, group key for the split, and verification of train–test separation. |
| Sources of variation | Fixed, crossed and sampled factors. Pairing unit, independent unit, counts per stratum and uncertainty procedure. |
| Frozen decision | Sample size, exclusions, missing-data handling, numerical tolerance and decision rule. Link the protocol version published before execution. |
| Evidence and limits | Input revisions, code version, reproduction command, per-unit outputs, scope of any independent check and status in `CLAIMS.md`. |

1. **Population and assignment.** State whether the claim concerns fresh seeds, unseen fixture templates, or unseen workflow families. Freeze the development and evaluation assignments at the corresponding level. For repeated local-model draws, record what resets and which randomness is independently sampled within a task.
2. **Information boundary.** List the online observation fields and their release times. Record which inputs are frozen in replay and which can change during rollout. Record the offline graph and observed-origin oracle as reference information conditions. Test that future events, hidden labels, and uninspected payloads are absent from online inputs.
3. **Primary comparison.** State the outcome, direction, practical margin, sample size in blocks, family mix, pairing and resampling rules, realized inspection budget, exclusions, and handling of missing observations. Show per-family estimates and block counts in the results. Treat new subgroup choices made after inspection as exploratory.
4. **Artifacts and decisions.** Publish the frozen protocol and code before collecting the reserved cohort. Archive the exact commands, input identities, interpreter and model versions, commands' exit statuses, and per-case outcomes. When reporting, distinguish reproduction of archived outputs, independent reconstruction from the specification, and replication on new data. Apply the evidence status in the [claim register](../CLAIMS.md).

# AgentLineage pilot results

The reference and sensitivity runs each evaluated 250 scenarios across five families and five seeds. Every scenario contains 40 scheduled publications. Each original run produced 6,750 policy-by-scenario measurements. Four core files matched byte for byte when regenerated on the original Python 3.11.9 environment. An independent Python 3.12.16 audit found a maximum absolute difference of 2.22 × 10⁻¹⁶ in the two numeric CSVs it compared. The [follow-up audit](AUDIT.md) adds an observed-origin oracle and breaks out first versus later alerts.

## A. Origin attribution

With a 20% periodic inspection budget, 98 scenarios contributed at least one true alert. The validated policy improved exact version attribution by **9.1 percentage points** over the last writer on those matched scenarios. The paired 95% interval was **+5.3 to +13.2 points**.

| Policy | Mean attribution accuracy at 20% |
| --- | ---: |
| Random publication | 5.3% |
| Last writer | 42.2% |
| Chronological provenance | 38.9% |
| Validated provenance | 51.3% |

With validator errors enabled, the corresponding advantage was **+7.2 points** over the last writer, with an interval of **+3.6 to +11.1 points** on 92 scenarios with a true alert.

## B. Recovery

Targeted recovery completed **93.2%** of deliverables, compared with **79.2%** under a global stop. The paired difference was **+14.0 points** with a 95% interval of **+11.3 to +17.3 points**. Targeted recovery left an average of **0.16 more invalid artifacts** than a global stop, with a paired interval of **+0.04 to +0.28**.

| Policy | Tasks completed | Remaining invalid artifacts per scenario | Faulty scenarios finishing with zero invalid artifacts |
| --- | ---: | ---: | ---: |
| No intervention | 91.9% | 2.52 | 18.5% |
| Global stop | 79.2% | 1.31 | 31.0% |
| Local stop | 88.7% | 1.48 | 30.0% |
| Targeted recovery | 93.2% | 1.47 | 33.5% |

The difference in the share of faulty scenarios finishing with zero invalid artifacts was **+2.5 points** for targeted recovery versus global stop, with an interval of **−0.5 to +6.0 points**. The sensitivity run preserved the completion advantage at **+16.2 points** and left **0.25 more invalid artifacts** per scenario under targeted recovery.

## C. Inspection under a budget

Prioritizing publications by transitive fan-out reduced publication recall at every partial budget in this benchmark. At 10%, recall was **8.2 points lower** than periodic inspection, with a paired 95% interval of **−11.2 to −5.3 points**. On a 0–39 publication index, the mean inspection slot was **6.8** for graph priority and **19.8** for periodic inspection. Fan-out concentrated the inspection budget early, ahead of much of the observed propagation.

| Inspected | Random recall | Periodic recall | Graph recall |
| ---: | ---: | ---: | ---: |
| 5% | 4.5% | 7.5% | 0.7% |
| 10% | 9.2% | 10.2% | 2.0% |
| 20% | 18.0% | 21.1% | 7.0% |
| 50% | 51.8% | 51.0% | 31.7% |
| 100% | 100% | 100% | 100% |

The sensitivity run showed **7.1 points lower** publication recall for graph priority than periodic inspection at the 10% budget. The reference result tests this specific fan-out rule under the workload and manifest assumptions in the [protocol](../docs/protocol.md).

## D. Local model pilot

Each model made 200 decisions on the same five plans as the small Python run. The two models returned well-formed actions throughout. Rule errors substantially changed the traces that the policies received.

| Executor | Correct model decisions | Rule errors | Format errors | Additional fault origins | Invalid publications |
| --- | ---: | ---: | ---: | ---: | ---: |
| Python | — | — | — | 0 | 12 |
| Qwen2.5 0.5B Instruct | 66 | 134 | 0 | 39 | 60 |
| SmolLM2 135M | 68 | 132 | 0 | 54 | 117 |

These are descriptive results for the tested prompt and model builds. The decision records show which behavior was due to model choices. The changing fault distributions limit comparisons of monitor scores between executors, and the five plans offer too little coverage to establish whether the A–C results generalize to model-driven agents.

## Data

- Reference run. [Configuration](reference/metadata.json) · [Summary](reference/summary.csv) · [Paired differences](reference/paired_differences.csv) · [Scenario metrics](reference/scenario_metrics.csv)
- Validator sensitivity. [Configuration](noisy/metadata.json) · [Summary](noisy/summary.csv) · [Paired differences](noisy/paired_differences.csv) · [Scenario metrics](noisy/scenario_metrics.csv)
- Python control for the model pilot. [Configuration](small-python/metadata.json) · [Summary](small-python/summary.csv)
- Qwen2.5 pilot. [Configuration](qwen/metadata.json) · [Decisions](qwen/decisions.jsonl) · [Summary](qwen/summary.csv)
- SmolLM2 pilot. [Configuration](smollm2/metadata.json) · [Decisions](smollm2/decisions.jsonl) · [Summary](smollm2/summary.csv)

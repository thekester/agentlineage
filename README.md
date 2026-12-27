# AgentLineage

AgentLineage is a synthetic benchmark for attributing and containing validation faults in workflows where four agents publish, consume, and revise shared artifacts. It compares origin attribution, recovery policies and inspection schedules on the same workloads.

[Scientific revision](results/scientific-revision/REPORT.md) · [Factorial recovery](results/factorial-recovery/REPORT.md) · [Attribution baselines](results/attribution-baselines/REPORT.md) · [Preregistered replication](results/factorial-preregistered/REPORT.md) · [Claims and evidence](CLAIMS.md)

## Exploratory studies for v0.4

At eight inspections per case, targeted recovery completed 93.22% of deliverables and left at least one invalid artifact in 51.53% of scenarios. Stopping the alerted author and withdrawing descendants gave 87.20% completion and 50.73% residual risk. These are new descriptive endpoints on the published 1,500 scenarios. [Pareto plot and paired estimates](results/residual-risk/REPORT.md)

The CSV pilot also showed concentrated choices. Qwen2.5 0.5B selected the first listed operation 93 times in 100 decisions. The new experiments vary prompt and schema order independently and apply recovery policies to actual model choices. [Model diagnostics](docs/model-panel-results.md) · [Study designs and reproduction commands](docs/exploratory-workflows.md)

In the four-task panel, reversing the displayed catalog changed all eight isolated 0.5B choices. Only three stayed in the first slot. The [one-page supplement](paper/position-supplement.pdf) explains the paired check. The [reading guide](docs/reading-guide.md) maps 22 papers to the research questions and identifies which apply to training studies.

## Run locally

The Python benchmark runs offline with Python 3.11 or newer and the standard library.

```powershell
python -m unittest discover -s tests -v
python -m agentlineage --output results/reproduction
python -m agentlineage --output results/reproduction-noisy --false-positive-rate 0.02 --false-negative-rate 0.10
```

Each output directory must be new. A regular run writes 250 scenarios. Use `--per-family 2 --bootstrap 100` for a quick run. Use `--seeds 13 29 47 71 101` to specify the default seeds explicitly.

## Scientific revision

The immutable v0.1.0 source and data are pinned to `d7f4d65209ddf0943db76c887951a218cfb714de`. The reproduction command extracts that commit from local Git and compares both archived runs without changing the checkout. The revision runner records each command, wall time and exit status. Use fresh output paths to reproduce the measurements.

```powershell
python scripts/reproduce_baseline.py --output results/reproduced-v01.json
python scripts/run_scientific_revision.py --output results/reproduced-revision
python scripts/run_scientific_revision.py --phase confirm-attribution confirm-recovery confirm-evaluate --output results/reproduced-confirmation
```

The revision uses Python and CPU-only Ollama with two already installed models. Select `--phase tests attribution attribution-noisy sensitivity` for the standard-library experiments. The optional `figures` phase requires Matplotlib. The [revision plan](docs/scientific-revision-plan.md) fixes the diagnostic variants, and the [held-out protocol](docs/confirmation.md) fixes the confirmation scope.

## Mechanism and workflow follow-up

```powershell
python -m experiments.factorial_recovery --output results/reproduced-factorial-recovery
python -m experiments.attribution_baselines --output results/reproduced-attribution-baselines
python -m experiments.workflow_pilot --output results/reproduced-workflow-pilot
```

The first two runs use the already published confirmation cohort for exploratory analysis. The factorial recovery report links to full traces and dependency graphs for every residual regression. The workflow pilot uses the two installed Qwen2.5 builds on CPU and checks two-stage synthetic function and CSV workflows with deterministic contracts. [Recovery case study](docs/recovery-degradations.md) · [Ranking protocol](docs/attribution-baselines.md) · [Workflow results](results/workflow-pilot/REPORT.md)

The [factorial and attribution audit](docs/factorial-attribution-audit.md) provides the reproduction commands, strict pairing checks, adjusted intervals and end-to-end denominators. [Factorial audit results](results/factorial-recovery-audit/REPORT.md) · [Attribution audit results](results/attribution-baselines-audit/REPORT.md)

The [literature audit](docs/literature-audit.md) documents the controlled repair endpoint, the workflow response diagnostics and the PROV-O export. [Repair results](results/literature-repair-audit/REPORT.md) · [Provenance export](results/literature-provenance-audit/publications.jsonld)

Two follow-ups exercise [trace-based behavior annotations](docs/behavior-contracts.md) and [repeated-trial workflow reliability](docs/workflow-reliability.md). [Behavior outcomes](results/behavior-contract-fixtures/REPORT.md) · [Reliability pilot](results/workflow-reliability-pilot/REPORT.md)

The [workflow oracle and replay audit](docs/workflow-oracle-and-replay.md) separates the scoring implementation from the runtime operations and tests frozen model inputs against interactive executions. [Archived score checks](results/workflow-oracle-audit/REPORT.md) · [Local replay results](results/workflow-mode-audit/REPORT.md)

## Resampling and prospective replication

The [historical sensitivity analysis](results/statistical-rigor/REPORT.md) compares scenario, seed and family bootstrap intervals. The [factorial preregistration](docs/preregistration-factorial.md) fixes the two primary margins and the 30-seed replication design. The [prospective report](results/factorial-preregistered/REPORT.md) records the first public GitHub commit, timestamp evidence and the separately published results. The [replication sensitivity analysis](results/statistical-rigor-replication/REPORT.md) compares the decision bounds under alternative resampling units.

The [noisy-validator replication](results/factorial-replication-r2/REPORT.md) passed both prespecified thresholds on 1,500 scenarios with exact provenance. Continuation added 6.70 completion points and descendant withdrawal reduced residual invalid versions by 0.496 per case while agents continued. [Frozen design](docs/preregistration-factorial-r2.md)

## Reproduce the follow-up audit

```powershell
python -m agentlineage --output results/reproduction-al-01
python -m agentlineage.sensitivity --output results/reproduction-al-04-06
python -m agentlineage.model_study --output results/reproduction-al-02 --repeat-inputs --interactive
python -m agentlineage.model_study --output results/reproduction-al-03 --prompts original examples numbered reversed rotated neutral
```

The attribution runner now exports one row per alert and method plus an observed-origin oracle. The sensitivity runner covers six graph shapes, streaming inspection, matched-cost recovery, and semantic faults. The model study uses the two local models below by default. See the [audit plan](docs/audit-protocol.md), the [reproducibility guide](docs/reproducibility.md), and the [held-out confirmation protocol](docs/confirmation.md).

The [short research note](paper/main.pdf) includes figures for alert timing and cost-matched recovery. The [literature review](docs/related-work.md) connects the design to multi-agent attribution and provenance. The [scientific methodology](docs/research-methodology.md) covers reproducibility, uncertainty, benchmark selection, and leakage.

### Optional model pilot

With Ollama running locally, the same simulator can delegate the choice of action to a model. Each model run defaults to one scenario per family.

```powershell
ollama pull qwen2.5:0.5b-instruct
ollama pull smollm2:135m
python -m agentlineage --model qwen2.5:0.5b-instruct --output results/reproduction-qwen
python -m agentlineage --model smollm2:135m --output results/reproduction-smollm2
python -m agentlineage --per-family 1 --output results/reproduction-small-python
```

The model sees only the role and input quantities for each publication. It chooses one of three actions in JSON. The simulator executes that action and records format failures separately from rule mistakes. See the [Ollama generate API](https://docs.ollama.com/api/generate).

## Run artifacts

| File | Contents |
| --- | --- |
| `metadata.json` | Seeds, validator settings, bootstrap replicates, model identifier and settings when applicable |
| `traces.jsonl` | Publications, payloads, exact version dependencies and deliverable keys |
| `ground_truth.jsonl` | Scenario family, injected faults, all actual origins, and origin sets per publication |
| `scenario_metrics.csv` | One row per scenario and policy setting |
| `summary.csv` | Scenario-level means and 95% bootstrap intervals |
| `paired_differences.csv` | Differences between methods on matched scenarios with 95% intervals |
| `attribution_alerts.csv` | First and later alerts, origin visibility, exact-version scores, and the oracle |
| `decisions.jsonl` | Expected and observed actions and their status for model runs |

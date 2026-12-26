# AgentLineage

AgentLineage is a synthetic benchmark for attributing and containing validation faults in workflows where four agents publish, consume, and revise shared artifacts. It compares origin attribution, recovery policies and inspection schedules on the same workloads.

[Scientific revision](results/scientific-revision/REPORT.md) · [Held-out confirmation](results/confirmation-r1/REPORT.md) · [Original pilot](results/REPORT.md) · [Claims and evidence](CLAIMS.md) · [Experimental protocol](docs/protocol.md)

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

## Reproduce the follow-up audit

```powershell
python -m agentlineage --output results/reproduction-al-01
python -m agentlineage.sensitivity --output results/reproduction-al-04-06
python -m agentlineage.model_study --output results/reproduction-al-02 --repeat-inputs --interactive
python -m agentlineage.model_study --output results/reproduction-al-03 --prompts original examples numbered reversed rotated neutral
```

The attribution runner now exports one row per alert and method plus an observed-origin oracle. The sensitivity runner covers six graph shapes, streaming inspection, matched-cost recovery, and semantic faults. The model study uses the two local models below by default. See the [audit plan](docs/audit-protocol.md), the [reproducibility guide](docs/reproducibility.md), and the [held-out confirmation protocol](docs/confirmation.md).

The [short research note](paper/main.pdf) includes figures for alert timing and cost-matched recovery.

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

# AgentLineage

AgentLineage is a synthetic benchmark for attributing and containing validation faults in workflows where four agents publish, consume, and revise shared artifacts. It compares origin attribution, recovery policies and inspection schedules on the same workloads.

[Read the pilot results](results/REPORT.md) and [the experimental protocol](docs/protocol.md).

## Run locally

The Python benchmark runs offline with Python 3.11 or newer and the standard library.

```powershell
python -m unittest discover -s tests -v
python -m agentlineage --output results/reproduction
python -m agentlineage --output results/reproduction-noisy --false-positive-rate 0.02 --false-negative-rate 0.10
```

Each output directory must be new. A regular run writes 250 scenarios. Use `--per-family 2 --bootstrap 100` for a quick run. Use `--seeds 13 29 47 71 101` to specify the default seeds explicitly.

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
| `decisions.jsonl` | Expected and observed actions and their status for model runs |

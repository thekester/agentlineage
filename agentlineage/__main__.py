import argparse
import csv
from dataclasses import asdict
from functools import partial
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError

from .benchmark import RECOVERY_LATENCY, compare, measure, run, summarize
from .model import choose_action, model_details, rollout
from .monitoring import Validation
from .scenarios import DEFAULT_SEEDS, generate_scenarios


def _csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the AgentLineage synthetic provenance benchmark.")
    parser.add_argument("--output", type=Path, required=True, help="directory to create for this run")
    parser.add_argument("--per-family", type=int, help="default: 50 for Python, 1 for an Ollama model")
    parser.add_argument("--seeds", type=int, nargs="+", default=DEFAULT_SEEDS)
    parser.add_argument("--bootstrap", type=int, default=1000, help="replicates per bootstrap interval")
    parser.add_argument("--false-positive-rate", type=float, default=0.0, help="validator probability from 0 to 1")
    parser.add_argument("--false-negative-rate", type=float, default=0.0, help="validator probability from 0 to 1")
    parser.add_argument("--model", help="full name of an installed local Ollama model, including its tag")
    args = parser.parse_args()
    per_family = args.per_family if args.per_family is not None else (1 if args.model else 50)
    if per_family < 1 or args.bootstrap < 1:
        parser.error("--per-family and --bootstrap must be positive")
    if args.output.exists():
        parser.error(f"output already exists: {args.output}")
    try:
        validation = Validation(args.false_positive_rate, args.false_negative_rate)
    except ValueError as error:
        parser.error(str(error))

    scenarios = generate_scenarios(per_family, tuple(args.seeds))
    decisions = []
    model = None
    planned_faults = {scenario.id: scenario.faults for scenario in scenarios}
    if args.model:
        try:
            model = model_details(args.model)
            decide = partial(choose_action, args.model)
            actual_scenarios = []
            traces = {}
            measurements = []
            for scenario in scenarios:
                actual, quantities, choices = rollout(scenario, decide)
                actual_scenarios.append(actual)
                traces[scenario.id] = quantities
                measurements.extend(measure(actual, quantities, validation))
                decisions.extend({"scenario_id": scenario.id} | asdict(choice) for choice in choices)
                print(f"{args.model}: completed {scenario.id}", flush=True)
            scenarios = tuple(actual_scenarios)
        except (URLError, TimeoutError, ValueError) as error:
            parser.exit(1, f"Ollama run failed: {error}\n")
    else:
        traces, measurements = run(scenarios, validation)
    summary = summarize(measurements, args.bootstrap)
    contrasts = compare(measurements, args.bootstrap)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".lineage-", dir=args.output.parent) as temporary:
        stage = Path(temporary) / "run"
        stage.mkdir()
        _jsonl(stage / "traces.jsonl", (
            {"scenario_id": case.id, "deliverables": sorted(case.plan.deliverables),
             "events": [asdict(event) | {"quantity": traces[case.id][event.step]} for event in case.plan.events]}
            for case in scenarios
        ))
        _jsonl(stage / "ground_truth.jsonl", (
            {"scenario_id": case.id, "family": case.family, "seed": case.seed,
             "faults": case.faults, "injected_faults": planned_faults[case.id],
             "origins": [sorted(sources) for sources in case.origins]}
            for case in scenarios
        ))
        _csv(stage / "scenario_metrics.csv", [row.row() for row in measurements])
        _csv(stage / "summary.csv", summary)
        _csv(stage / "paired_differences.csv", contrasts)
        if decisions:
            _jsonl(stage / "decisions.jsonl", decisions)
        metadata = {"schema_version": 1, "scenarios": len(scenarios), "per_family": per_family,
                    "seeds": args.seeds, "bootstrap_replicates": args.bootstrap,
                    "recovery_latency": RECOVERY_LATENCY, "validation": asdict(validation), "model": model}
        (stage / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8", newline="\n")
        stage.rename(args.output.resolve())

    print(f"Wrote {len(scenarios)} scenarios and {len(measurements)} measurements to {args.output}")


if __name__ == "__main__":
    main()

import argparse
from dataclasses import asdict
from functools import partial
from pathlib import Path
from platform import python_version
from urllib.error import URLError

from .artifacts import publish_directory, write_csv, write_json, write_jsonl
from .benchmark import RECOVERY_LATENCY, compare, measure, run, summarize
from .model import choose_action, model_details, rollout
from .monitoring import Validation
from .scenarios import DEFAULT_SEEDS, generate_scenarios


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the AgentLineage synthetic provenance benchmark.")
    parser.add_argument("--output", type=Path, required=True, help="directory to create for this run")
    parser.add_argument("--per-family", type=int, help="default: 50 for Python, 1 for an Ollama model")
    parser.add_argument("--seeds", type=int, nargs="+", default=DEFAULT_SEEDS)
    parser.add_argument("--bootstrap", type=int, default=1000, help="replicates per bootstrap interval")
    parser.add_argument("--false-positive-rate", type=float, default=0.0, help="validator probability from 0 to 1")
    parser.add_argument("--false-negative-rate", type=float, default=0.0, help="validator probability from 0 to 1")
    parser.add_argument("--model", help="full name of an installed local Ollama model, including its tag")
    parser.add_argument("--attribution-only", action="store_true", help="run the fixed 20%% periodic attribution comparison only")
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
    attribution = []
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
                measurements.extend(measure(actual, quantities, validation, attribution, attribution_only=args.attribution_only))
                decisions.extend({"scenario_id": scenario.id} | asdict(choice) for choice in choices)
                print(f"{args.model}: completed {scenario.id}", flush=True)
            scenarios = tuple(actual_scenarios)
        except (URLError, TimeoutError, ValueError) as error:
            parser.exit(1, f"Ollama run failed: {error}\n")
    else:
        traces, measurements = run(scenarios, validation, attribution, attribution_only=args.attribution_only)
    summary = summarize(measurements, args.bootstrap)
    contrasts = compare(measurements, args.bootstrap)

    with publish_directory(args.output) as stage:
        write_jsonl(stage / "traces.jsonl", (
            {"scenario_id": case.id, "deliverables": sorted(case.plan.deliverables),
             "events": [asdict(event) | {"quantity": traces[case.id][event.step]} for event in case.plan.events]}
            for case in scenarios
        ))
        write_jsonl(stage / "ground_truth.jsonl", (
            {"scenario_id": case.id, "family": case.family, "seed": case.seed,
             "faults": case.faults, "injected_faults": planned_faults[case.id],
             "origins": [sorted(sources) for sources in case.origins]}
            for case in scenarios
        ))
        write_csv(stage / "scenario_metrics.csv", [row.row() for row in measurements])
        write_csv(stage / "summary.csv", summary)
        write_csv(stage / "paired_differences.csv", contrasts)
        write_csv(stage / "attribution_alerts.csv", attribution)
        if decisions:
            write_jsonl(stage / "decisions.jsonl", decisions)
        metadata = {"schema_version": 3, "scenarios": len(scenarios), "per_family": per_family,
                    "seeds": args.seeds, "bootstrap_replicates": args.bootstrap,
                    "recovery_latency": RECOVERY_LATENCY, "validation": asdict(validation),
                    "model": model, "python": python_version(), "attribution_only": args.attribution_only}
        write_json(stage / "metadata.json", metadata)

    print(f"Wrote {len(scenarios)} scenarios and {len(measurements)} measurements to {args.output}")


if __name__ == "__main__":
    main()

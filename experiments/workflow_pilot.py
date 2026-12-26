"""Evaluate two local models on frozen, bounded workflow tasks."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from functools import partial
from pathlib import Path
from platform import python_version
from statistics import mean, variance
from time import perf_counter
from urllib.error import URLError

from agentlineage.artifacts import publish_directory, write_csv, write_json, write_jsonl
from agentlineage.benchmark import bootstrap_interval
from agentlineage.model import StructuredAction, choose_structured_action_diagnostic, model_details, running_model
from agentlineage.workflow_tasks import CSV, SOFTWARE, build_tasks


MODELS = ("qwen2.5:0.5b-instruct", "qwen2.5:1.5b-instruct")
FAILURE_COUNTS = {"format_errors": "malformed_response", "unsupported_actions": "unsupported_action",
                  "generation_limits": "generation_limit", "incomplete_generations": "incomplete_generation",
                  "blocked_stages": "blocked_by_previous_stage"}
BRIEFS = {
    "offset": "Apply an upward calibration correction of three units per reading.",
    "scale": "Convert every reading to units worth half the original unit.",
    "non_negative": "Saturate values at a minimum of zero.",
    "cap": "Saturate values at a maximum of ten.",
    "magnitude": "Keep the size of each reading and drop its sign.",
    "halves": "Map each integer to the lower integer bound of its half.",
    "invert": "Reflect all readings across zero.",
    "parity": "Set the low-bit indicator independently for each integer.",
    "remainder": "Wrap values into a seven-element cycle numbered 0 through 6.",
    "squared": "Compute the second power of each reading.",
    "strict_positive": "Emit an indicator for readings strictly above zero.",
    "normalize_code": "Standardize customer identifiers by stripping whitespace at each end and converting letters to capitals.",
    "normalize_status": "Standardize status tokens by dropping outer whitespace and using lowercase.",
    "paid_rows": "Retain transactions bearing the exact value paid in the status field.",
    "positive_units": "Keep transactions carrying a unit count above zero.",
    "positive_cents": "Discard rows with a zero or negative amount in cents.",
    "unique_code": "Resolve identical customer identifiers by taking the earliest occurrence in the current table.",
    "sort_code": "Order raw customer identifiers lexicographically from low to high without reordering ties.",
    "sort_units": "Rank transactions by decreasing number of units and keep the original relative order for equal counts.",
    "reverse_rows": "Read the rows from the bottom of the table to the top.",
    "first_three": "Take the current table's three-row prefix.",
    "drop_first": "Discard the row currently at the top of the table.",
    "sort_cents": "Rank rows by decreasing monetary amount and break ties with their current order.",
    "code_a": "Restrict the table to customer identifiers beginning with an uppercase A.",
    "discount": "Reduce each amount by $0.75 while flooring the resulting cents at zero.",
    "add_fee": "Apply a flat $0.60 charge to every transaction's cents value.",
    "line_total": "Interpret cents as a per-unit price and store the extended price in its place.",
    "reset_refund_units": "Zero the unit count on records marked with the exact status token refund.",
}


def _prompt(environment, action: str, inputs: tuple, stage: int) -> str:
    rules = "\n".join(f"{name} — {operation.requirement}" for name, operation in environment.operations.items())
    sample = environment.display(inputs[:4])
    return (f"You are responsible for stage {stage} of a two-stage {environment.name} workflow. "
            "Select the single operation that implements the business request for this stage.\n"
            f"Request: {BRIEFS[action]}\nCurrent input sample:\n{sample}\n"
            f"Operation catalog:\n{rules}\nReturn the operation name in the JSON action field.")


def _evaluate(environment, task, choose):
    expected_first, expected_second = task.steps
    actions = tuple(environment.operations)
    first = choose(_prompt(environment, expected_first, task.inputs, 1), actions)
    before_second = environment.operations[first.action].apply(task.inputs) if first.action is not None else None
    second = StructuredAction(None, "blocked_by_previous_stage") if before_second is None else choose(
        _prompt(environment, expected_second, before_second, 2), actions)
    final = environment.operations[second.action].apply(before_second) if second.action is not None else None
    second_on_reference = environment.operations[second.action].apply(task.intermediate) if second.action is not None else None
    if before_second is None:
        workflow_status = "stage_one_failed"
    elif second.action is None:
        workflow_status = "stage_two_failed"
    else:
        workflow_status = "pass" if final == task.expected else "wrong_final_state"
    return {
        "task": task.id, "environment": environment.name, "first_action": first.action, "second_action": second.action,
        "first_status": first.status, "second_status": second.status, "workflow_status": workflow_status,
        "model_requests": 1 + int(before_second is not None),
        "correct_actions": int(first.action == expected_first) + int(second.action == expected_second),
        "stage_one_pass": int(before_second == task.intermediate),
        "stage_two_on_reference_pass": int(second_on_reference == task.expected) if before_second is not None else None,
        "workflow_pass": int(workflow_status == "pass"),
        "first_output": before_second, "final_output": final,
    } | {column: (first.status, second.status).count(status) for column, status in FAILURE_COUNTS.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--smoke", action="store_true", help="exercise both environments and models with two tasks per environment")
    args = parser.parse_args()
    if args.output.exists() or args.workers < 1:
        parser.error("provide a new output directory and a positive worker count")
    started = perf_counter()
    tasks_per_environment = 2 if args.smoke else 50
    datasets = [(environment, build_tasks(environment, tasks_per_environment)) for environment in (SOFTWARE, CSV)]
    details, decisions, metrics, comparisons = [], [], [], []
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            for model in MODELS:
                description = model_details(model, cpu=True)
                choose = partial(choose_structured_action_diagnostic, model, cpu=True)
                for environment, tasks in datasets:
                    rows = list(executor.map(lambda task: _evaluate(environment, task, choose), tasks))
                    decisions.extend({"model": model} | row for row in rows)
                    outcomes = [row["workflow_pass"] for row in rows]
                    metrics.append({"model": model, "environment": environment.name, "tasks": len(rows),
                                    "workflow_passes": sum(outcomes), "workflow_pass_rate": mean(outcomes),
                                    "workflow_sample_variance": variance(outcomes),
                                    "stage_one_passes": sum(row["stage_one_pass"] for row in rows),
                                    "stage_two_attempted": sum(row["model_requests"] == 2 for row in rows),
                                    "stage_two_on_reference_passes": sum(row["stage_two_on_reference_pass"] or 0 for row in rows),
                                    "action_accuracy": mean(row["correct_actions"] / 2 for row in rows),
                                    "model_requests": sum(row["model_requests"] for row in rows),
                                    "wrong_final_states": sum(row["workflow_status"] == "wrong_final_state" for row in rows)}
                                   | {column: sum(row[column] for row in rows) for column in FAILURE_COUNTS})
                    print(f"{model} {environment.name}: {sum(outcomes)}/{len(rows)} workflows passed", flush=True)
                description["runtime"] = running_model(model)
                if description["runtime"] and description["runtime"]["size_vram"]:
                    raise ValueError(f"CPU-only workflow run used VRAM for {model}")
                details.append(description)
    except (URLError, TimeoutError, ValueError) as error:
        parser.exit(1, f"local workflow study failed: {error}\n")

    outcome_by_task = {(row["task"], row["model"]): row["workflow_pass"] for row in decisions}
    for environment, tasks in datasets:
        differences = [outcome_by_task[task.id, MODELS[1]] - outcome_by_task[task.id, MODELS[0]] for task in tasks]
        comparisons.append({"environment": environment.name, "treatment": MODELS[1], "baseline": MODELS[0],
                            "paired_sample_variance": variance(differences)}
                           | bootstrap_interval({environment.name: differences}, 10_000))
    with publish_directory(args.output) as stage:
        write_jsonl(stage / "tasks.jsonl", (asdict(task) | {"environment": environment.name,
                    "requests": [BRIEFS[action] for action in task.steps]} for environment, tasks in datasets for task in tasks))
        write_jsonl(stage / "decisions.jsonl", decisions)
        write_csv(stage / "metrics.csv", metrics)
        write_csv(stage / "paired_differences.csv", comparisons)
        classification = "integration_smoke" if args.smoke else "exploratory_synthetic_workflow_pilot"
        write_json(stage / "metadata.json", {"classification": classification, "schema_version": 2, "seed": 18079,
                   "tasks_per_environment": tasks_per_environment,
                   "models": details, "workers": args.workers, "total_model_requests": sum(row["model_requests"] for row in decisions),
                   "operation_catalogs": {environment.name: {name: op.requirement for name, op in environment.operations.items()}
                                          for environment, _ in datasets},
                   "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})


if __name__ == "__main__":
    main()

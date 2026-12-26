"""Measure repeated-trial reliability on frozen local workflow tasks."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from math import comb, isfinite
from pathlib import Path
from platform import python_version
from random import Random
from statistics import mean
from time import perf_counter
from urllib.error import URLError

from agentlineage.artifacts import publish_directory, write_csv, write_json, write_jsonl
from agentlineage.model import choose_structured_action_diagnostic, model_details, running_model
from agentlineage.workflow_tasks import CSV, SOFTWARE, build_tasks
from experiments.workflow_pilot import BRIEFS, MODELS, _evaluate


def build_trial_design(datasets, trials_per_task, schedule_seed):
    if trials_per_task < 2:
        raise ValueError("a repeated-trial design needs at least two trials per task")
    keys = [(environment.name, task.id, trial) for environment, tasks in datasets
            for task in tasks for trial in range(1, trials_per_task + 1)]
    seeds = iter(Random(schedule_seed).sample(range(2**31), 2 * len(keys)))
    return [{"environment": environment, "task": task, "trial": trial,
             "stage_one_seed": next(seeds), "stage_two_seed": next(seeds)}
            for environment, task, trial in keys]


def evaluate_trial(model, environment, task, trial, temperature):
    stage_seeds = iter((trial["stage_one_seed"], trial["stage_two_seed"]))

    def choose(prompt, actions):
        return choose_structured_action_diagnostic(model, prompt, actions, cpu=True,
                                                   seed=next(stage_seeds), temperature=temperature)

    return {"model": model} | trial | _evaluate(environment, task, choose)


def _trial_key(row):
    return row["environment"], row["task"], row["trial"]


def summarize_trials(rows, design, models):
    expected = {_trial_key(trial): trial for trial in design}
    if not expected or len(expected) != len(design) or not models or len(set(models)) != len(models):
        raise ValueError("the design requires distinct trials and model identifiers")
    counts = set(Counter((environment, task) for environment, task, _ in expected).values())
    if len(counts) != 1 or min(counts) < 2:
        raise ValueError("each task must have the same planned number of repetitions")
    stage_seeds = {trial[field] for trial in design for field in ("stage_one_seed", "stage_two_seed")}
    if len(stage_seeds) != 2 * len(design):
        raise ValueError("the stage seeds must be distinct within the trial design")
    remaining = {(model, key) for model in models for key in expected}
    outcomes = defaultdict(list)
    for row in rows:
        key = _trial_key(row)
        identity = row["model"], key
        if identity not in remaining:
            raise ValueError(f"unexpected or duplicate trial: {identity}")
        for field in ("stage_one_seed", "stage_two_seed"):
            if row.get(field) != expected[key][field]:
                raise ValueError(f"trial changed {field}: {identity}")
        passed = row.get("workflow_pass")
        if type(passed) not in (int, bool) or passed not in (0, 1):
            raise ValueError(f"missing or invalid binary workflow outcome: {identity}")
        outcomes[row["model"], key[0], key[1]].append(int(passed))
        remaining.remove(identity)
    if remaining:
        raise ValueError(f"missing {len(remaining)} scheduled trials")

    tasks, groups = [], defaultdict(list)
    for (model, environment, task), passed in sorted(outcomes.items()):
        successes, count = sum(passed), len(passed)
        for k in range(1, count + 1):
            favorable, possible = comb(successes, k), comb(count, k)
            row = {"model": model, "environment": environment, "task": task, "k": k,
                   "trials": count, "successes": successes, "favorable_subsets": favorable,
                   "all_subsets": possible, "pass_hat_k": favorable / possible}
            tasks.append(row)
            groups[model, environment, k].append(row)

    aggregate = [{"model": model, "environment": environment, "k": k, "tasks": len(task_rows),
                  "trials": sum(row["trials"] for row in task_rows), "successes": sum(row["successes"] for row in task_rows),
                  "pass_hat_k": mean(row["pass_hat_k"] for row in task_rows)}
                 for (model, environment, k), task_rows in groups.items()]
    return tasks, aggregate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tasks-per-environment", type=int, required=True)
    parser.add_argument("--trials", type=int, required=True)
    parser.add_argument("--temperature", type=float, default=.7)
    parser.add_argument("--schedule-seed", type=int, default=6151)
    args = parser.parse_args()
    if (args.output.exists() or not 1 <= args.tasks_per_environment <= 50 or args.trials < 2
            or not isfinite(args.temperature) or args.temperature <= 0):
        parser.error("use a new directory, 1–50 tasks per environment, at least two trials, and positive finite temperature")
    started = perf_counter()
    datasets = tuple((environment, build_tasks(environment, args.tasks_per_environment)) for environment in (SOFTWARE, CSV))
    design = build_trial_design(datasets, args.trials, args.schedule_seed)
    lookup = {(environment.name, task.id): (environment, task) for environment, tasks in datasets for task in tasks}
    decisions, models = [], []
    try:
        for model in MODELS:
            description = model_details(model, cpu=True)
            description["options"]["temperature"] = args.temperature
            del description["options"]["seed"]
            for trial in design:
                environment, task = lookup[trial["environment"], trial["task"]]
                decisions.append(evaluate_trial(model, environment, task, trial, args.temperature))
            description["runtime"] = running_model(model)
            if description["runtime"] and description["runtime"]["size_vram"]:
                raise ValueError(f"CPU-only reliability run used VRAM for {model}")
            models.append(description)
            print(f"{model}: completed {len(design)} planned workflow trials", flush=True)
    except (URLError, TimeoutError, ValueError) as error:
        parser.exit(1, f"local reliability run failed: {error}\n")

    task_scores, aggregate = summarize_trials(decisions, design, MODELS)
    with publish_directory(args.output) as stage:
        write_jsonl(stage / "tasks.jsonl", (asdict(task) | {"environment": environment.name,
                    "requests": [BRIEFS[action] for action in task.steps]} for environment, tasks in datasets for task in tasks))
        write_csv(stage / "trial_schedule.csv", design)
        write_jsonl(stage / "decisions.jsonl", decisions)
        write_csv(stage / "task_reliability.csv", task_scores)
        write_csv(stage / "environment_reliability.csv", aggregate)
        write_json(stage / "metadata.json", {"classification": "exploratory_fixed_task_reliability",
                   "models": models, "tasks_per_environment": args.tasks_per_environment, "trials_per_task": args.trials,
                   "schedule_seed": args.schedule_seed, "temperature": args.temperature, "planned_workflows": len(decisions),
                   "actual_model_requests": sum(row["model_requests"] for row in decisions),
                   "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})


if __name__ == "__main__":
    main()

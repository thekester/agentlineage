"""Collect real bounded choices, replay interventions, then sample interactive continuations."""

import argparse
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from random import Random
from statistics import mean

from agentlineage.artifacts import publish_directory, write_csv, write_json, write_jsonl
from agentlineage.interventions import FACTORIAL_POLICIES
from agentlineage.model import choose_structured_action_diagnostic, model_details, running_model
from agentlineage.workflow_recovery import execute, plan
from agentlineage.workflow_tasks import SOFTWARE, CSV, build_tasks
from experiments.workflow_pilot import BRIEFS, MODELS


def schedule(count, trials):
    rng = Random("workflow-recovery-v1")
    seeds = iter(rng.sample(range(1_000_000, 2_000_000_000), 10 * count * trials))
    for env in (SOFTWARE, CSV):
        tasks = build_tasks(env)
        for i, task in enumerate(tasks[:count]):
            other = tasks[(i + 1) % len(tasks)]
            steps = plan(env, task, other)
            for trial in range(1, trials + 1):
                key = {"environment": env.name, "task": task.id, "secondary": other.id, "trial": trial}
                yield env, i, key, steps, tuple(next(seeds) for _ in steps)


def chooser(env, model, seeds):
    rules = "\n".join(f"{name} — {op.requirement}" for name, op in env.operations.items())

    def request(number, author, target, inputs, available):
        prompt = (f"You are the {author} agent at stage {number} of a five-stage {env.name} workflow. "
                  "Select the single operation that implements the business request for this stage.\n"
                  f"Available publications: {available}\nRequest: {BRIEFS[target]}\n"
                  f"Current input sample:\n{env.display(inputs[:4])}\nOperation catalog:\n{rules}\n"
                  "Return the operation name in the JSON action field.")
        return choose_structured_action_diagnostic(model, prompt, tuple(env.operations), cpu=True,
                                                   temperature=0.7, seed=seeds[number - 1])
    return request


def run(panel, models, interactive_tasks, make_chooser=chooser, *, progress=False):
    traces, journals, outcomes = {}, [], []
    for mode in ("uninterrupted", "offline", "interactive"):
        for model in models:
            for index, (env, i, key, steps, seeds) in enumerate(panel):
                if mode == "interactive" and i >= interactive_tasks:
                    continue
                choose = None if mode == "offline" else make_chooser(env, model, seeds)
                policies = {"none": None} if mode == "uninterrupted" else FACTORIAL_POLICIES
                for name, policy in policies.items():
                    events, scores = execute(env, steps, choose, policy=policy, trace=traces.get((model, index)))
                    if mode == "uninterrupted":
                        traces[model, index] = events
                    identity = key | {"model": model, "mode": mode, "policy": name}
                    journals.append(identity | {"events": events})
                    outcomes.append(identity | scores)
            if progress:
                print(mode, model, len(outcomes), flush=True)
    return journals, outcomes


def summarize(outcomes):
    groups = defaultdict(list)
    for row in outcomes:
        groups[row["environment"], row["model"], row["mode"], row["policy"]].append(row)
    result = []
    for (environment, model, mode, policy), rows in groups.items():
        result.append({"environment": environment, "model": model, "mode": mode, "policy": policy,
                       "trials": len(rows), "tasks": len({r["task"] for r in rows}),
                       "new_requests": sum(r["new_requests"] for r in rows),
                       "inspections": sum(r["inspections"] for r in rows),
                       "alerts": sum(bool(r["alert"]) for r in rows)}
                      | {field: mean(r[field] for r in rows) for field in
                         ("task_completion_rate", "remaining_invalid_artifacts", "joint_safe_completion")})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=int, default=50)
    parser.add_argument("--interactive-tasks", type=int, default=2)
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or not 0 <= args.interactive_tasks <= args.tasks <= 50 or min(args.trials, args.tasks) < 1:
        parser.error("use a new directory, positive trials and 0 <= interactive tasks <= tasks (1 to 50)")
    panel = list(schedule(args.tasks, args.trials))
    models = [model_details(name, cpu=True) for name in MODELS]
    for model in models:
        model["options"].pop("seed")
        model["options"]["temperature"] = 0.7
    with publish_directory(args.output) as out:
        write_jsonl(out / "schedule.jsonl", (key | {"steps": list(map(asdict, steps)), "seeds": seeds}
                                             for _, _, key, steps, seeds in panel))
        journals, outcomes = run(panel, MODELS, args.interactive_tasks, progress=True)
        for model in models:
            model["runtime_at_end"] = running_model(model["name"])
        write_jsonl(out / "journals.jsonl", journals)
        write_csv(out / "outcomes.csv", outcomes)
        write_csv(out / "summary.csv", summarize(outcomes))
        write_json(out / "metadata.json", {"classification": "exploratory", "models": models,
                   "tasks_per_environment": args.tasks, "interactive_tasks_per_environment": args.interactive_tasks,
                   "trials": args.trials, "actual_model_requests": sum(r["new_requests"] for r in outcomes)})


if __name__ == "__main__":
    main()

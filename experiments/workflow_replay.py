"""Compare standalone frozen workflow decisions with paired interactive executions."""

import argparse
from collections import defaultdict
from dataclasses import asdict, dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from platform import python_version
from time import perf_counter
from urllib.error import URLError

from agentlineage.artifacts import publish_directory, write_csv, write_json, write_jsonl
from agentlineage.model import choose_structured_action_diagnostic, model_details, running_model
from agentlineage.workflow_tasks import CSV, SOFTWARE, build_tasks
from experiments.workflow_pilot import MODELS, _evaluate, _prompt


@dataclass(frozen=True)
class FrozenInput:
    environment: str
    task: str
    stage: int
    prompt: str
    actions: tuple[str, ...]


def freeze_inputs(environment, task):
    actions = tuple(environment.operations)
    return tuple(FrozenInput(environment.name, task.id, index, _prompt(environment, action, state, index), actions)
                 for index, (action, state) in enumerate(zip(task.steps, (task.inputs, task.intermediate), strict=True), 1))


def evaluate_replay(environment, task, fixture, choose):
    rows = []
    for item, initial, target, correct_action in zip(fixture, (task.inputs, task.intermediate),
                                                     (task.intermediate, task.expected), task.steps, strict=True):
        response = choose(item.prompt, item.actions)
        actual = environment.operations[response.action].apply(initial) if response.action is not None else None
        rows.append({"environment": item.environment, "task": item.task, "stage": item.stage,
                     "response_status": response.status, "action": response.action, "action_match": response.action == correct_action,
                     "exact_output": actual == target, "output": actual})
    return rows


def _evaluate_pair(model, environment, task, fixture, choose, replay_first):
    inputs = []

    def record_rollout(prompt, actions):
        inputs.append({"stage": len(inputs) + 1, "prompt": prompt, "actions": actions})
        return choose(prompt, actions)

    if replay_first:
        replay = evaluate_replay(environment, task, fixture, choose)
        rollout = _evaluate(environment, task, record_rollout)
    else:
        rollout = _evaluate(environment, task, record_rollout)
        replay = evaluate_replay(environment, task, fixture, choose)
    identity = {"model": model, "environment": environment.name, "task": task.id}
    if inputs[0]["prompt"] != fixture[0].prompt or len(inputs) != rollout["model_requests"]:
        raise RuntimeError(f"unmatched workflow request accounting for {task.id}")
    second_attempted = len(inputs) == 2
    paired = identity | {"replay_first": replay_first, "rollout_stage_two_attempted": second_attempted,
                         "stage_one_action_same": rollout["first_action"] == replay[0]["action"],
                         "stage_two_prompt_matches": inputs[-1]["prompt"] == fixture[1].prompt if second_attempted else None,
                         "rollout_stage_two_action_match": rollout["second_action"] == task.steps[1],
                         "replay_stage_two_action_match": replay[1]["action_match"],
                         "replay_stage_two_exact_output": replay[1]["exact_output"],
                         "rollout_stage_two_on_reference_rescore": rollout["stage_two_on_reference_pass"],
                         "rollout_workflow_pass": rollout["workflow_pass"]}
    return paired, [identity | row for row in inputs], [identity | row for row in replay], identity | rollout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks-per-environment", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or not 1 <= args.tasks_per_environment <= 50:
        parser.error("use a new output directory and 1–50 tasks per environment")
    started = perf_counter()
    pairs = [(environment, task, freeze_inputs(environment, task)) for environment in (SOFTWARE, CSV)
             for task in build_tasks(environment, args.tasks_per_environment)]
    paired, rollout_inputs, replay_decisions, rollout_decisions, details = [], [], [], [], []
    try:
        for model in MODELS:
            description = model_details(model, cpu=True)
            choose = partial(choose_structured_action_diagnostic, model, cpu=True)
            for index, (environment, task, fixture) in enumerate(pairs):
                result, inputs, replay, rollout = _evaluate_pair(model, environment, task, fixture, choose, index % 2 == 0)
                paired.append(result)
                rollout_inputs.extend(inputs)
                replay_decisions.extend(replay)
                rollout_decisions.append(rollout)
            description["runtime"] = running_model(model)
            if description["runtime"] and description["runtime"]["size_vram"]:
                raise ValueError(f"CPU-only replay used VRAM for {model}")
            details.append(description)
            print(f"{model}: completed {len(pairs)} paired workflows", flush=True)
    except (URLError, TimeoutError, ValueError) as error:
        parser.exit(1, f"local replay failed: {error}\n")

    groups = defaultdict(list)
    for row in paired:
        groups[row["model"], row["environment"]].append(row)
    metrics = [{"model": model, "environment": env, "tasks": len(rows),
                "rollout_stage_two_attempted": sum(row["rollout_stage_two_attempted"] for row in rows),
                "stage_two_prompt_changed": sum(row["stage_two_prompt_matches"] is False for row in rows),
                "replay_stage_two_action_matches": sum(row["replay_stage_two_action_match"] for row in rows),
                "rollout_stage_two_action_matches": sum(row["rollout_stage_two_action_match"] for row in rows),
                "replay_stage_two_exact_outputs": sum(row["replay_stage_two_exact_output"] for row in rows),
                "rollout_workflow_passes": sum(row["rollout_workflow_pass"] for row in rows)}
               for (model, env), rows in groups.items()]
    with publish_directory(args.output) as stage:
        fixture_path = stage / "replay_inputs.jsonl"
        write_jsonl(fixture_path, (asdict(item) for _, _, fixture in pairs for item in fixture))
        write_jsonl(stage / "task_targets.jsonl", ({"environment": env.name} | asdict(task) for env, task, _ in pairs))
        write_jsonl(stage / "rollout_inputs.jsonl", rollout_inputs)
        write_jsonl(stage / "replay_decisions.jsonl", replay_decisions)
        write_jsonl(stage / "rollout_decisions.jsonl", rollout_decisions)
        write_csv(stage / "paired_tasks.csv", paired)
        write_csv(stage / "metrics.csv", metrics)
        write_json(stage / "metadata.json", {"classification": "exploratory_fixed_task_replay_comparison",
                   "models": details, "tasks_per_environment": args.tasks_per_environment,
                   "replay_inputs_sha256": sha256(fixture_path.read_bytes()).hexdigest(),
                   "paired_tasks": len(paired), "replay_requests": len(replay_decisions), "rollout_requests": len(rollout_inputs),
                   "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})


if __name__ == "__main__":
    main()

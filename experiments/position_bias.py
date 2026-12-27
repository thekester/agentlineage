"""Cross prompt order, schema order and identifiers on the frozen CSV panel."""

import argparse
from dataclasses import asdict, dataclass
from functools import partial
from pathlib import Path
from random import Random

from agentlineage.artifacts import publish_directory, write_json, write_jsonl
from agentlineage.model import StructuredAction, choose_structured_action_diagnostic, model_details, running_model
from agentlineage.workflow_tasks import CSV, build_tasks
from experiments.workflow_pilot import MODELS, _prompt


CATALOG = tuple(CSV.operations)
ARMS = "ABCDEFGH"


@dataclass(frozen=True)
class Presentation:
    prompt_order: tuple[str, ...]
    enum_order: tuple[str, ...]
    labels: dict[str, str]

    def request(self, target, inputs, stage):
        header = _prompt(CSV, target, inputs, stage).split("Operation catalog:\n")[0]
        rules = "\n".join(f"{self.labels[name]} — {CSV.operations[name].requirement}"
                          for name in self.prompt_order)
        return (header + "Operation catalog:\n" + rules + "\nReturn the operation name in the JSON action field.",
                tuple(self.labels[name] for name in self.enum_order))


def balanced_orders(tasks, channel):
    rng = Random(f"position-v1/{channel}")
    slots = list(range(len(CATALOG)))
    orders = {}
    for stage in (1, 2):
        for i, task in enumerate(tasks):
            if i % len(slots) == 0:
                rng.shuffle(slots)
            target = task.steps[stage - 1]
            other = [name for name in CATALOG if name != target]
            rng.shuffle(other)
            other.insert(slots[i % len(slots)], target)
            orders[task.id, stage] = tuple(other)
    return orders


def design(tasks):
    prompts = balanced_orders(tasks, "prompt")
    enums = balanced_orders(tasks, "enum")
    codes = [f"op{i:02}" for i in range(len(CATALOG))]
    Random("position-v1/names").shuffle(codes)
    opaque = dict(zip(CATALOG, codes, strict=True))
    original = {name: name for name in CATALOG}
    reversed_order = CATALOG[::-1]
    result = {}
    for key, prompt in prompts.items():
        enum = enums[key]
        for arm, (p, e) in zip(ARMS, (
            (CATALOG, CATALOG), (reversed_order, CATALOG), (CATALOG, reversed_order),
            (reversed_order, reversed_order), (prompt, CATALOG), (CATALOG, enum),
            (prompt, enum), (prompt, enum),
        ), strict=True):
            result[*key, arm] = Presentation(p, e, opaque if arm == "H" else original)
    return result


def evaluate(task, schedule, arm, mode, model, choose):
    actual = task.inputs
    rows = []
    for stage, (target, reference, expected) in enumerate(zip(
            task.steps, (task.inputs, task.intermediate), (task.intermediate, task.expected), strict=True), 1):
        view = schedule[task.id, stage, arm]
        inputs = reference if mode == "isolated" else actual
        if inputs is None:
            decision = StructuredAction(None, "blocked_by_previous_stage")
        else:
            prompt, actions = view.request(target, inputs, stage)
            decision = choose(prompt, actions)
        action = {label: name for name, label in view.labels.items()}.get(decision.action)
        actual = CSV.operations[action].apply(inputs) if action else None
        rows.append({
            "task": task.id, "stage": stage, "arm": arm, "mode": mode, "model": model,
            "status": decision.status, "response": decision.action, "action": action, "target": target,
            "prompt_position": view.prompt_order.index(action) + 1 if action else None,
            "enum_position": view.enum_order.index(action) + 1 if action else None,
            "target_prompt_position": view.prompt_order.index(target) + 1,
            "target_enum_position": view.enum_order.index(target) + 1,
            "action_match": action == target, "exact_state": actual == expected,
            "model_requests": int(inputs is not None and model != "first_displayed"),
            "input": inputs, "output": actual,
        })
    return rows


def first_displayed(prompt, actions):
    name = prompt.split("Operation catalog:\n")[1].split(" — ")[0]
    return StructuredAction(name, "accepted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=int, default=50, choices=range(1, 51))
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a fresh directory")
    tasks = build_tasks(CSV, args.tasks)
    schedule = design(tasks)
    models = [] if args.baseline_only else [model_details(m, cpu=True) for m in MODELS]
    rows = []
    with publish_directory(args.output) as out:
        write_jsonl(out / "tasks.jsonl", map(asdict, tasks))
        write_jsonl(out / "schedule.jsonl", ({"task": t, "stage": s, "arm": a} | asdict(v)
                                             for (t, s, a), v in schedule.items()))
        for mode in ("isolated", "interactive"):
            for detail in [{"name": "first_displayed"}, *models]:
                name = detail["name"]
                choose = first_displayed if name == "first_displayed" else partial(
                    choose_structured_action_diagnostic, name, cpu=True)
                for task in tasks:
                    for arm in ARMS:
                        rows.extend(evaluate(task, schedule, arm, mode, name, choose))
                if name != "first_displayed":
                    detail["runtime"] = running_model(name)
                    if detail["runtime"] and detail["runtime"]["size_vram"]:
                        raise ValueError("unexpected VRAM use")
                print(mode, name, len(rows), flush=True)
        write_jsonl(out / "decisions.jsonl", rows)
        write_json(out / "metadata.json", {"classification": "exploratory", "tasks": len(tasks),
                   "models": models, "model_requests": sum(row["model_requests"] for row in rows)})


if __name__ == "__main__":
    main()

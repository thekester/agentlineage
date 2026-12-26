import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from functools import partial
import hashlib
import json
from pathlib import Path
from platform import python_version
from random import Random
from statistics import mean
from urllib.error import URLError

from .artifacts import publish_directory, write_csv, write_json, write_jsonl
from .model import (
    ACTIONS, PROMPTS, choose_for_role, format_prompt, model_details, replay_inputs, rollout, running_model,
)
from .scenarios import DEFAULT_SEEDS, expected_action, generate_scenarios


MODELS = ("qwen2.5:0.5b-instruct", "smollm2:135m")
DEVELOPMENT_SEEDS = (107, 131, 173, 197, 233)
TEST_SEEDS = (307, 331, 373, 397, 433)
FIXTURE_SEED = 947


@dataclass(frozen=True)
class Example:
    scenario_id: str
    step: int
    role: str
    inputs: tuple[int, ...]
    expected: str


def _examples(scenarios):
    for scenario in scenarios:
        for event, inputs in replay_inputs(scenario):
            yield Example(scenario.id, event.step, event.agent, inputs, expected_action(inputs))


def development_majority() -> str:
    development = Counter(example.expected for example in _examples(generate_scenarios(25, DEVELOPMENT_SEEDS)))
    return max(ACTIONS, key=development.__getitem__)


def frozen_examples(per_class: int) -> tuple[tuple[Example, ...], str]:
    if per_class < 1:
        raise ValueError("per_class must be positive")
    pool = defaultdict(list)
    for example in _examples(generate_scenarios(max(50, per_class), TEST_SEEDS)):
        pool[example.expected].append(example)
    rng = Random(FIXTURE_SEED)
    selected = [example for action in ACTIONS for example in rng.sample(pool[action], per_class)]
    rng.shuffle(selected)
    return tuple(selected), development_majority()


def load_fixture(path: Path) -> tuple[Example, ...]:
    examples = []
    keys = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        data = json.loads(line)
        example = Example(**(data | {"inputs": tuple(data["inputs"])}))
        if any(type(quantity) is not int for quantity in example.inputs):
            raise ValueError("fixture inputs must be integer quantities")
        if example.expected != expected_action(example.inputs):
            raise ValueError("fixture expected action disagrees with the Python rule")
        key = example.scenario_id, example.step
        if key in keys:
            raise ValueError(f"duplicate fixture publication {key!r}")
        keys.add(key)
        examples.append(example)
    if not examples:
        raise ValueError("fixture must contain replay examples")
    return tuple(examples)


def score_predictions(predictions: list[tuple[str, str | None]]) -> dict:
    matrix = Counter(predictions)
    actual = Counter(expected for expected, _ in predictions)
    chosen = Counter(choice for _, choice in predictions)
    supported = [action for action in ACTIONS if actual[action]]
    correct = sum(matrix[action, action] for action in ACTIONS)
    return {
        "n": len(predictions), "accuracy": correct / len(predictions),
        "balanced_accuracy": mean(matrix[action, action] / actual[action] for action in supported),
        "macro_f1": mean(2 * matrix[action, action] / (actual[action] + chosen[action]) for action in supported),
        "format_error_rate": chosen[None] / len(predictions),
        **{f"chosen_{action}_rate": chosen[action] / len(predictions) for action in ACTIONS},
    }


def _summaries(rows: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    groups = defaultdict(list)
    for row in rows:
        experiment = row["model"], row["mode"], row["prompt"]
        prediction = row["expected"], row["choice"]
        for dimension, value in (("all", "all"), ("role", row["role"]), ("position_quartile", row["step"] // 10 + 1)):
            groups[(*experiment, dimension, value)].append(prediction)
    scores, matrices, distributions = [], [], []
    for (model, mode, prompt, dimension, group), predictions in groups.items():
        fields = {"model": model, "mode": mode, "prompt": prompt, "dimension": dimension, "group": group}
        scores.append(fields | score_predictions(predictions))
        if dimension == "all":
            counts = Counter(predictions)
            matrices.extend(fields | {"expected": expected, "chosen": chosen or "format_error",
                                     "count": counts[expected, chosen]}
                            for expected in ACTIONS for chosen in (*ACTIONS, None))
            observed = Counter(choice for _, choice in predictions)
            expected_counts = Counter(expected for expected, _ in predictions)
            distributions.extend(fields | {"action": action or "format_error", "expected_count": expected_counts[action],
                                           "chosen_count": observed[action]} for action in (*ACTIONS, None))
    return scores, matrices, distributions


def main() -> None:
    parser = argparse.ArgumentParser(description="Run fixed-input replay and interactive model diagnostics.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--models", nargs="+", default=MODELS)
    parser.add_argument("--prompts", choices=PROMPTS, nargs="+", default=("original",))
    parser.add_argument("--per-class", type=int, default=100)
    parser.add_argument("--fixture", type=Path, help="load a frozen JSONL fixture instead of sampling one")
    parser.add_argument("--device", choices=("cpu", "auto"), default="cpu")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--interactive", action="store_true", help="also run original-prompt closed-loop trials")
    parser.add_argument("--repeat-inputs", action="store_true", help="request each replay example, including identical inputs")
    args = parser.parse_args()
    if args.output.exists() or min(args.per_class, args.workers) < 1:
        parser.error("use a new output directory and positive counts")
    if args.interactive and "original" not in args.prompts:
        parser.error("interactive trials use the original prompt")

    try:
        examples, majority = (load_fixture(args.fixture), development_majority()) if args.fixture else frozen_examples(args.per_class)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(f"invalid replay fixture: {error}")
    cpu = args.device == "cpu"
    unique_inputs = list(dict.fromkeys((example.role, example.inputs) for example in examples))
    replay_inputs = [(example.role, example.inputs) for example in examples]
    rows = [asdict(example) | {"model": "development_majority", "mode": "replay", "prompt": "fixed",
                               "choice": majority} for example in examples]
    rows.extend(asdict(example) | {"model": "python_rule", "mode": "replay", "prompt": "fixed",
                                  "choice": expected_action(example.inputs)} for example in examples)
    details, counts, runs = [], [], []
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            for model in args.models:
                details.append(model_details(model, cpu=cpu))
                choose = partial(choose_for_role, model, cpu=cpu)
                for prompt in args.prompts:
                    requests = replay_inputs if args.repeat_inputs else unique_inputs
                    choices = list(executor.map(lambda entry: choose(*entry, prompt), requests))
                    answers = dict(zip(requests, choices, strict=True))
                    scored = choices if args.repeat_inputs else (answers[entry] for entry in replay_inputs)
                    rows.extend(asdict(example) | {"model": model, "mode": "replay", "prompt": prompt,
                                                   "choice": choice}
                                for example, choice in zip(examples, scored, strict=True))
                    counts.append({"model": model, "mode": "replay", "prompt": prompt, "calls": len(requests)})
                    print(f"{model} {prompt}: {len(requests)} requests for {len(examples)} replay examples", flush=True)
                if args.interactive:
                    scenarios = generate_scenarios(1, DEFAULT_SEEDS)
                    paired_examples = list(_examples(scenarios))
                    paired_keys = list(dict.fromkeys((example.role, example.inputs) for example in paired_examples))
                    original_answers = {(row["role"], row["inputs"]): row["choice"] for row in rows
                                        if row["model"] == model and row["prompt"] == "original"}
                    missing = [entry for entry in paired_keys if entry not in original_answers]
                    paired_answers = executor.map(lambda entry: choose(*entry, "original"), missing)
                    original_answers.update(zip(missing, paired_answers, strict=True))
                    rows.extend(asdict(example) | {"model": model, "mode": "replay_paired", "prompt": "original",
                                                   "choice": original_answers[example.role, example.inputs]}
                                for example in paired_examples)
                    counts.append({"model": model, "mode": "replay_paired", "prompt": "original", "calls": len(missing)})
                    outcomes = executor.map(lambda case: rollout(case, lambda event, inputs: choose(
                        event.agent, inputs, "original")), scenarios)
                    for scenario, (actual, quantities, decisions) in zip(scenarios, outcomes, strict=True):
                        runs.append({"model": model, "scenario_id": scenario.id, "injected_faults": scenario.faults,
                                     "faults": actual.faults, "invalid_publications": sum(value < 0 for value in quantities)})
                        for decision, event in zip(decisions, scenario.plan.events, strict=True):
                            rows.append(asdict(decision) | {"model": model, "mode": "interactive", "prompt": "original",
                                        "scenario_id": scenario.id, "role": event.agent,
                                        "inputs": [quantities[parent] for parent in event.parents]})
                    counts.append({"model": model, "mode": "interactive", "prompt": "original", "calls": len(paired_examples)})
                    print(f"{model} original: {len(paired_examples)} interactive requests", flush=True)
                loaded = running_model(model)
                details[-1]["running_model"] = loaded
                if cpu and loaded and loaded["size_vram"]:
                    raise ValueError(f"Ollama reported GPU-resident weights for CPU-only model {model}")
    except (URLError, TimeoutError, ValueError) as error:
        parser.exit(1, f"Ollama run failed: {error}\n")

    metrics, matrices, distributions = _summaries(rows)
    with publish_directory(args.output) as stage:
        write_jsonl(stage / "fixture.jsonl", (asdict(example) for example in examples))
        write_jsonl(stage / "decisions.jsonl", rows)
        write_csv(stage / "metrics.csv", metrics)
        write_csv(stage / "confusion.csv", matrices)
        write_csv(stage / "class_distribution.csv", distributions)
        write_csv(stage / "role_accuracy.csv", [row for row in metrics if row["dimension"] == "role"])
        write_csv(stage / "request_counts.csv", counts)
        if runs:
            write_jsonl(stage / "interactive_outcomes.jsonl", runs)
        write_json(stage / "metadata.json", {"models": details, "prompts": args.prompts, "python": python_version(),
                   "test_seeds": TEST_SEEDS if args.fixture is None else None, "development_seeds": DEVELOPMENT_SEEDS,
                   "fixture_seed": FIXTURE_SEED if args.fixture is None else None,
                   "class_counts": dict(Counter(example.expected for example in examples)),
                   "fixture_sha256": hashlib.sha256((stage / "fixture.jsonl").read_bytes()).hexdigest(),
                   "fixture_input": str(args.fixture) if args.fixture else None, "device": args.device, "workers": args.workers,
                   "development_majority": majority, "replay_unique_inputs": len(unique_inputs), "repeat_inputs": args.repeat_inputs,
                   "prompt_templates": {prompt: format_prompt("intake", (8, -2), prompt) for prompt in args.prompts}})


if __name__ == "__main__":
    main()

from collections.abc import Callable
from dataclasses import dataclass, replace
import json
from urllib.request import Request, urlopen

from .scenarios import Event, Scenario, apply_action, expected_action


ACTIONS = ("source", "combine", "flag")
OLLAMA_ENDPOINT = "http://127.0.0.1:11434"
GENERATION_OPTIONS = {"temperature": 0, "seed": 13, "num_predict": 64, "num_ctx": 1024}


@dataclass(frozen=True)
class Decision:
    step: int
    expected: str
    choice: str | None
    status: str


def _request(path: str, payload: dict | None = None) -> dict:
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(OLLAMA_ENDPOINT + path, data=body, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=90) as response:
        return json.load(response)


def model_details(model: str) -> dict:
    models = _request("/api/tags")["models"]
    if not any(item["name"] == model for item in models):
        raise ValueError(f"Ollama model {model!r} is not installed locally. Use its full name with tag.")
    entry = next(item for item in models if item["name"] == model)
    return {"name": model, "digest": entry["digest"], "options": GENERATION_OPTIONS}


def choose_action(model: str, event: Event, inputs: tuple[int, ...]) -> str | None:
    prompt = (
        f"You handle lot records as the {event.agent} agent. Choose exactly one action.\n"
        "With no inputs choose source. If an input is negative choose flag. "
        "If there are inputs and none is negative choose combine.\n"
        f"Inputs: {json.dumps(inputs)}\nReturn an action as JSON."
    )
    response = _request("/api/generate", {
        "model": model, "prompt": prompt, "stream": False, "options": GENERATION_OPTIONS,
        "format": {"type": "object", "properties": {"action": {"type": "string", "enum": ACTIONS}},
                   "required": ["action"], "additionalProperties": False},
    })
    if response.get("done_reason") != "stop":
        return None
    try:
        data = json.loads(response["response"])
    except json.JSONDecodeError:
        return None
    if isinstance(data, dict) and set(data) == {"action"} and data["action"] in ACTIONS:
        return data["action"]
    return None


def rollout(
    scenario: Scenario, decide: Callable[[Event, tuple[int, ...]], str | None],
) -> tuple[Scenario, tuple[int, ...], tuple[Decision, ...]]:
    quantities: list[int] = []
    origins: list[frozenset[int]] = []
    decisions: list[Decision] = []
    faults = set(scenario.faults)
    for event, source in zip(scenario.plan.events, scenario.source_quantities, strict=True):
        inputs = tuple(quantities[parent] for parent in event.parents)
        expected = expected_action(inputs)
        choice = decide(event, inputs)
        status = "format_error" if choice is None else "correct" if choice == expected else "rule_error"
        decisions.append(Decision(event.step, expected, choice, status))

        quantity = apply_action(choice or expected, source, inputs)
        roots: frozenset[int] = frozenset()
        if quantity < 0:
            roots = roots.union(*(origins[parent] for parent in event.parents))
            if not roots:
                faults.add(event.step)
                roots = frozenset({event.step})
        if event.step in scenario.faults:
            quantity -= abs(quantity) + 1
            roots |= {event.step}
        quantities.append(quantity)
        origins.append(roots)
    return replace(scenario, faults=tuple(sorted(faults)), origins=tuple(origins)), tuple(quantities), tuple(decisions)

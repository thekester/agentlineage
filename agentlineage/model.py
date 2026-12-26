from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
import json
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .scenarios import Event, Scenario, apply_action, execute, expected_action


ACTIONS = ("source", "combine", "flag")
PROMPTS = ("original", "examples", "numbered", "reversed", "rotated", "neutral",
           "linebreaks", "rules_reversed", "schema_reversed")
OLLAMA_ENDPOINT = "http://127.0.0.1:11434"
GENERATION_OPTIONS = {"temperature": 0, "seed": 13, "num_predict": 64, "num_ctx": 1024}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_LOCAL_HTTP = build_opener(ProxyHandler({}), _NoRedirect())


@dataclass(frozen=True)
class Decision:
    step: int
    expected: str
    choice: str | None
    status: str


def _request(path: str, payload: dict | None = None) -> dict:
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(OLLAMA_ENDPOINT + path, data=body, headers={"Content-Type": "application/json"})
    with _LOCAL_HTTP.open(request, timeout=90) as response:
        return json.load(response)


def generation_options(cpu: bool) -> dict:
    return GENERATION_OPTIONS | ({"num_gpu": 0, "num_thread": 4} if cpu else {})


def model_details(model: str, *, cpu: bool = False) -> dict:
    models = _request("/api/tags")["models"]
    entry = next((item for item in models if item["name"] == model), None)
    if entry is None:
        raise ValueError(f"Ollama model {model!r} is not installed locally. Use its full name with tag.")
    if model.endswith((":cloud", "-cloud")) or entry.get("remote_host") or entry.get("remote_model"):
        raise ValueError(f"Ollama model {model!r} delegates inference to a remote service")
    return {"name": model, "digest": entry["digest"], "options": generation_options(cpu)}


def running_model(model: str) -> dict | None:
    for entry in _request("/api/ps")["models"]:
        if entry["name"] == model:
            return {"size": entry.get("size"), "size_vram": entry.get("size_vram")}
    return None


def format_prompt(role: str, inputs: tuple[int, ...], variant: str) -> tuple[str, dict[str, str]]:
    rules = {
        "source": "With no inputs choose {source}.",
        "flag": "If an input is negative choose {flag}.",
        "combine": "If there are inputs and none is negative choose {combine}.",
    }
    if variant not in PROMPTS:
        raise ValueError(f"unknown prompt {variant!r}")
    labels = dict(zip(ACTIONS, ("a", "b", "c") if variant == "neutral" else ACTIONS, strict=True))
    order = tuple(rules)
    if variant in ("reversed", "rules_reversed"):
        order = order[::-1]
    elif variant == "rotated":
        order = order[1:] + order[:1]
    sentences = [rules[action].format_map(labels) for action in order]
    rule_text = " ".join(sentences)
    if variant == "numbered":
        rule_text = "\n".join(f"{index}. {rule}" for index, rule in enumerate(sentences, 1))
    if variant == "linebreaks":
        rule_text = "\n".join(sentences)
    if variant == "examples":
        rule_text += '\nExamples: [] -> {"action":"source"}; [8,2] -> {"action":"combine"}; [4,-2] -> {"action":"flag"}.'
    schema_order = tuple(reversed(ACTIONS)) if variant in ("reversed", "schema_reversed") else ACTIONS
    if variant == "rotated":
        schema_order = ("flag", "source", "combine")
    prompt = (f"You handle lot records as the {role} agent. Choose exactly one action.\n"
              f"{rule_text}\nInputs: {json.dumps(inputs)}\nReturn an action as JSON.")
    return prompt, {labels[action]: action for action in schema_order}


def choose_action(model: str, event: Event, inputs: tuple[int, ...], variant: str = "original") -> str | None:
    return choose_for_role(model, event.agent, inputs, variant)


def choose_for_role(model: str, role: str, inputs: tuple[int, ...], variant: str, *, cpu: bool = False) -> str | None:
    prompt, actions = format_prompt(role, inputs, variant)
    response = _request("/api/generate", {
        "model": model, "prompt": prompt, "stream": False, "options": generation_options(cpu),
        "format": {"type": "object", "properties": {"action": {"type": "string", "enum": list(actions)}},
                   "required": ["action"], "additionalProperties": False},
    })
    if response.get("done_reason") != "stop":
        return None
    try:
        data = json.loads(response["response"])
    except json.JSONDecodeError:
        return None
    if isinstance(data, dict) and set(data) == {"action"} and isinstance(data["action"], str):
        return actions.get(data["action"])
    return None


def _decision(step: int, expected: str, choice: str | None) -> Decision:
    status = "format_error" if choice is None else "correct" if choice == expected else "rule_error"
    return Decision(step, expected, choice, status)


def replay_inputs(scenario: Scenario) -> Iterator[tuple[Event, tuple[int, ...]]]:
    quantities = execute(scenario)
    for event in scenario.plan.events:
        yield event, tuple(quantities[parent] for parent in event.parents)


def replay(scenario: Scenario, decide: Callable[[Event, tuple[int, ...]], str | None]) -> tuple[Decision, ...]:
    return tuple(_decision(event.step, expected_action(inputs), decide(event, inputs))
                 for event, inputs in replay_inputs(scenario))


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
        decisions.append(_decision(event.step, expected, choice))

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

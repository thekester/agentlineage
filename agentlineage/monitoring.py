from dataclasses import dataclass
from math import ceil
from random import Random

from .scenarios import Plan


INSPECTION_POLICIES = ("random", "periodic", "graph")
ATTRIBUTION_POLICIES = ("random", "last_writer", "chronological", "validated")
BUDGETS = (5, 10, 20, 50, 100)


@dataclass(frozen=True)
class Observation:
    step: int
    alert: bool


@dataclass(frozen=True)
class Validation:
    false_positive: float = 0.0
    false_negative: float = 0.0

    def __post_init__(self) -> None:
        if not (0 <= self.false_positive <= 1 and 0 <= self.false_negative <= 1):
            raise ValueError("validator error rates must be between 0 and 1")

    def check(self, quantity: int, step: int, seed: str | int) -> bool:
        invalid = quantity < 0
        error_rate = self.false_negative if invalid else self.false_positive
        return invalid ^ (Random(f"validation/{seed}/{step}").random() < error_rate)


def select_inspections(plan: Plan, policy: str, budget: int, seed: str | int) -> tuple[int, ...]:
    if not 0 <= budget <= 100:
        raise ValueError("inspection budget must be between 0 and 100 percent")
    steps = range(len(plan.events))
    count = ceil(len(steps) * budget / 100)
    if not count:
        return ()
    rng = Random(f"schedule/{seed}")
    if policy == "random":
        return tuple(sorted(rng.sample(steps, count)))
    if policy == "periodic":
        phase = rng.random()
        return tuple(int((index + phase) * len(steps) / count) for index in range(count))
    if policy == "graph":
        downstream_counts = [0] * len(steps)
        for ancestors in plan.ancestors():
            for ancestor in ancestors:
                downstream_counts[ancestor] += 1
        ranking = sorted(steps, key=lambda step: (-downstream_counts[step], rng.random()))
        return tuple(sorted(ranking[:count]))
    raise ValueError(f"unknown inspection policy {policy!r}")


def inspect(
    quantities: tuple[int, ...], steps: tuple[int, ...], seed: str | int,
    validation: Validation = Validation(),
) -> tuple[Observation, ...]:
    return tuple(Observation(step, validation.check(quantities[step], step, seed)) for step in steps)


def _validated_origin(plan: Plan, step: int, evidence: dict[int, bool]) -> int:
    pending = list(plan.events[step].parents)
    visited = set()
    origin = step
    while pending:
        ancestor = pending.pop()
        if ancestor in visited or evidence.get(ancestor) is False:
            continue
        visited.add(ancestor)
        if evidence.get(ancestor) is True:
            origin = min(origin, ancestor)
        pending.extend(plan.events[ancestor].parents)
    return origin


def attribute(
    plan: Plan, observations: tuple[Observation, ...], policy: str, seed: str | int,
) -> dict[int, int]:
    if policy not in ATTRIBUTION_POLICIES:
        raise ValueError(f"unknown attribution policy {policy!r}")
    ancestors = plan.ancestors() if policy == "chronological" else ()
    rng = Random(f"attribution/{seed}")
    predictions: dict[int, int] = {}
    evidence: dict[int, bool] = {}
    for observation in observations:
        step = observation.step
        evidence[step] = observation.alert
        if not observation.alert:
            continue
        if policy == "random":
            origin = rng.randrange(step + 1)
        elif policy == "last_writer":
            origin = step
        elif policy == "chronological":
            origin = min(ancestors[step], default=step)
        else:
            origin = _validated_origin(plan, step, evidence)
        predictions[step] = origin
    return predictions

from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, replace
from math import ceil
from random import Random

from .scenarios import Event, Plan


INSPECTION_POLICIES = ("random", "periodic", "graph")
ATTRIBUTION_POLICIES = ("random", "last_writer", "chronological", "validated")
BUDGETS = (5, 10, 20, 50, 100)


@dataclass(frozen=True)
class Observation:
    step: int
    alert: bool


@dataclass(frozen=True, slots=True)
class InspectionMetadata:
    step: int
    parents: tuple[int, ...]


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


class OnlineInspector:
    """Spend one slot per window using only edges already presented."""

    def __init__(self, total_events: int, budget: int):
        if total_events < 1 or not 0 <= budget <= 100:
            raise ValueError("a positive horizon and a budget between 0 and 100 are required")
        count = ceil(total_events * budget / 100)
        self._total_events = total_events
        self._ends = tuple(total_events * index // count - 1 for index in range(1, count + 1))
        self._window = 0
        self._spent = False
        self._references: Counter[int] = Counter()
        self._next_step = 0

    def offer(self, event: InspectionMetadata) -> bool:
        if self._next_step == self._total_events:
            raise ValueError("stream exceeds declared publication count")
        if event.step != self._next_step or any(parent < 0 or parent >= event.step for parent in event.parents):
            raise ValueError("offer one publication at a time in dependency order")
        self._next_step += 1
        if not self._ends or self._window == len(self._ends):
            return False
        last_chance = event.step == self._ends[self._window]
        structurally_active = len(event.parents) > 1 or any(self._references[parent] for parent in event.parents)
        inspect_now = not self._spent and (last_chance or structurally_active)
        self._references.update(event.parents)
        if last_chance:
            self._window += 1
            self._spent = False
        else:
            self._spent |= inspect_now
        return inspect_now

    def finish(self) -> None:
        if self._next_step != self._total_events:
            raise ValueError("stream ended before its declared publication count")


def _visible_parents(event: Event, seed: str | int, keep_probability: float) -> tuple[int, ...]:
    return tuple(parent for parent in event.parents
                 if Random(f"edge/{seed}/{event.step}/{parent}").random() < keep_probability)


def partial_plan(plan: Plan, seed: str | int, keep_probability: float = .5) -> Plan:
    if not 0 <= keep_probability <= 1:
        raise ValueError("edge retention probability must be between 0 and 1")
    events = tuple(replace(event, parents=_visible_parents(event, seed, keep_probability)) for event in plan.events)
    return replace(plan, events=events)


def _notices(publications: Iterable[Event], seed: str | int, partial: bool) -> Iterator[InspectionMetadata]:
    for event in publications:
        parents = _visible_parents(event, seed, .5) if partial else event.parents
        yield InspectionMetadata(event.step, parents)


def inspect_online(
    publications: Iterable[Event], policy: OnlineInspector, read_payload: Callable[[int], int],
    seed: str | int, validation: Validation = Validation(), *, partial: bool = False,
) -> tuple[Observation, ...]:
    observations = []
    for notice in _notices(publications, seed, partial):
        if policy.offer(notice):
            quantity = read_payload(notice.step)
            observations.append(Observation(notice.step, validation.check(quantity, notice.step, seed)))
    policy.finish()
    return tuple(observations)


def periodic_slots(publications: int, inspections: int, seed: str | int) -> tuple[int, ...]:
    if not 0 <= inspections <= publications:
        raise ValueError("inspection count must fit within the publication horizon")
    phase = Random(f"schedule/{seed}").random()
    return tuple(int((index + phase) * publications / inspections) for index in range(inspections))


def select_inspections(plan: Plan, policy: str, budget: int, seed: str | int) -> tuple[int, ...]:
    if not 0 <= budget <= 100:
        raise ValueError("inspection budget must be between 0 and 100 percent")
    steps = range(len(plan.events))
    count = ceil(len(steps) * budget / 100)
    if not count:
        return ()
    rng = Random(f"schedule/{seed}")
    if policy in ("online", "partial"):
        online = OnlineInspector(len(steps), budget)
        slots = tuple(notice.step for notice in _notices(plan.events, seed, policy == "partial") if online.offer(notice))
        online.finish()
        return slots
    if policy == "random":
        return tuple(sorted(rng.sample(steps, count)))
    if policy == "periodic":
        return periodic_slots(len(steps), count, seed)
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


def validated_origin(dependencies: tuple[tuple[int, ...], ...], step: int, evidence: dict[int, bool]) -> int:
    pending = list(dependencies[step])
    visited = set()
    origin = step
    while pending:
        ancestor = pending.pop()
        if ancestor in visited or evidence.get(ancestor) is False:
            continue
        visited.add(ancestor)
        if evidence.get(ancestor) is True:
            origin = min(origin, ancestor)
        pending.extend(dependencies[ancestor])
    return origin


def attribute(
    plan: Plan, observations: tuple[Observation, ...], policy: str, seed: str | int,
) -> dict[int, int]:
    if policy not in ATTRIBUTION_POLICIES:
        raise ValueError(f"unknown attribution policy {policy!r}")
    ancestors = plan.ancestors() if policy == "chronological" else ()
    dependencies = tuple(event.parents for event in plan.events) if policy == "validated" else ()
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
            origin = validated_origin(dependencies, step, evidence)
        predictions[step] = origin
    return predictions

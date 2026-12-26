from dataclasses import dataclass
from enum import StrEnum
from itertools import combinations
from random import Random


DEFAULT_SEEDS = (13, 29, 47, 71, 101)
AGENTS = ("intake", "review", "assembly", "dispatch")
EVENT_COUNT = 40


class Family(StrEnum):
    NOMINAL = "nominal"
    ISOLATED = "isolated"
    PROPAGATED = "propagated"
    INDEPENDENT = "independent"
    CORRECTED = "corrected"


@dataclass(frozen=True)
class Event:
    step: int
    agent: str
    artifact: str
    version: int
    parents: tuple[int, ...]


@dataclass(frozen=True)
class Plan:
    events: tuple[Event, ...]
    deliverables: frozenset[str]

    def ancestors(self) -> tuple[frozenset[int], ...]:
        ancestors = []
        for event in self.events:
            parents = frozenset(event.parents)
            ancestors.append(parents.union(*(ancestors[parent] for parent in parents)))
        return tuple(ancestors)


@dataclass(frozen=True)
class Scenario:
    id: str
    family: Family
    seed: int
    plan: Plan
    source_quantities: tuple[int, ...]
    faults: tuple[int, ...]
    origins: tuple[frozenset[int], ...]


def _plan(rng: Random) -> Plan:
    events: list[Event] = []
    heads: dict[str, int] = {}
    revision_steps = set(rng.sample(range(8, EVENT_COUNT - 3), 7))
    agents = list(AGENTS)
    for step in range(EVENT_COUNT):
        if step % len(agents) == 0:
            rng.shuffle(agents)
        artifact = f"lot-{step:02d}"
        version = 1
        if step in revision_steps:
            artifact = rng.choice(list(heads))
            version = events[heads[artifact]].version + 1

        recent = [prior for prior in heads.values() if prior >= step - 12]
        count = rng.choices((0, 1, 2), weights=(4, 5, 2))[0]
        parents = tuple(sorted(rng.sample(recent, min(count, len(recent)))))
        events.append(Event(step, agents[step % len(agents)], artifact, version, parents))
        heads[artifact] = step

    delivery_steps = range(5, EVENT_COUNT, 6)
    deliverables = frozenset(events[step].artifact for step in delivery_steps)
    return Plan(tuple(events), deliverables)


def _fault_candidates(plan: Plan) -> dict[Family, list[tuple[int, ...]]]:
    ancestors = plan.ancestors()
    downstream_counts = [0] * len(plan.events)
    for sources in ancestors:
        for source in sources:
            downstream_counts[source] += 1

    corrected = []
    previous_versions: dict[str, int] = {}
    for event in plan.events:
        previous = previous_versions.get(event.artifact)
        if previous is not None and previous not in ancestors[event.step]:
            corrected.append((previous,))
        previous_versions[event.artifact] = event.step

    return {
        Family.NOMINAL: [()],
        Family.ISOLATED: [(step,) for step, count in enumerate(downstream_counts) if count == 0],
        Family.PROPAGATED: [(step,) for step, count in enumerate(downstream_counts) if count >= 2],
        Family.INDEPENDENT: [
            (left.step, right.step)
            for left, right in combinations(plan.events, 2)
            if left.agent != right.agent and left.step not in ancestors[right.step]
        ],
        Family.CORRECTED: corrected,
    }


def generate_scenarios(
    per_family: int = 50, seeds: tuple[int, ...] = DEFAULT_SEEDS,
) -> tuple[Scenario, ...]:
    if per_family < 1 or not seeds:
        raise ValueError("a positive family size and at least one seed are required")
    identifiers = list(range(per_family * len(Family)))
    Random(f"identifiers/{seeds}").shuffle(identifiers)
    scenarios = []
    for family in Family:
        for index in range(per_family):
            seed = seeds[index % len(seeds)]
            scenario_id = f"case-{identifiers.pop():04d}"
            rng = Random(f"scenario/{seed}/{family}/{index}")
            while True:
                plan = _plan(rng)
                candidates = _fault_candidates(plan)
                if all(candidates.values()):
                    break
            faults = rng.choice(candidates[family])
            fault_set = frozenset(faults)
            ancestors = plan.ancestors()
            origins = tuple(fault_set.intersection(sources | {step}) for step, sources in enumerate(ancestors))
            quantities = tuple(rng.randint(1, 100) for _ in plan.events)
            scenarios.append(Scenario(scenario_id, family, seed, plan, quantities, faults, origins))
    return tuple(sorted(scenarios, key=lambda scenario: scenario.id))


def expected_action(inputs: tuple[int, ...]) -> str:
    if any(quantity < 0 for quantity in inputs):
        return "flag"
    return "combine" if inputs else "source"


def apply_action(action: str, source_quantity: int, inputs: tuple[int, ...]) -> int:
    if action == "flag":
        return sum(quantity for quantity in inputs if quantity < 0) or -1
    if action == "combine":
        return sum(inputs) % 101
    if action == "source":
        return source_quantity
    raise ValueError(f"unknown agent action {action!r}")


def execute(scenario: Scenario) -> tuple[int, ...]:
    quantities: list[int] = []
    for event, source in zip(scenario.plan.events, scenario.source_quantities, strict=True):
        inputs = tuple(quantities[parent] for parent in event.parents)
        quantity = apply_action(expected_action(inputs), source, inputs)
        if event.step in scenario.faults:
            quantity -= abs(quantity) + 1
        quantities.append(quantity)
    return tuple(quantities)

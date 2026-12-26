from dataclasses import dataclass, replace
from random import Random

from .scenarios import AGENTS, Event, Family, Plan, Scenario


TOPOLOGIES = ("chain", "star", "tree", "diamond", "random_dag", "modular_dag")
SEMANTIC_KINDS = ("quantity", "unit_stale", "revision", "local_annotation", "mixed")


def _parents(topology: str, step: int, rng: Random) -> tuple[int, ...]:
    if not step:
        return ()
    if topology == "chain":
        return (step - 1,)
    if topology == "star":
        return (0,)
    if topology == "tree":
        return ((step - 1) // 2,)
    if topology == "diamond":
        position = step % 4
        if position == 3:
            return (step - 2, step - 1)
        return (step - max(1, position),)
    if topology == "random_dag":
        if step <= 2:
            return (step - 1,)
        count = min(step, rng.choices((0, 1, 2), weights=(3, 5, 2))[0])
        return tuple(sorted(rng.sample(range(max(0, step - 12), step), count)))
    if topology == "modular_dag":
        if step < 3:
            return ()
        return (step - 3, step - 1) if step % 11 == 0 else (step - 3,)
    raise ValueError(f"unknown topology {topology!r}")


def make_plan(topology: str, agent_count: int, publications: int, seed: int | str) -> Plan:
    if topology not in TOPOLOGIES or not 2 <= agent_count <= publications or publications < 12:
        raise ValueError("use a supported topology and 2 to publications agents for at least 12 events")
    roles = [*AGENTS[:agent_count], *(f"agent-{index + 1}" for index in range(len(AGENTS), agent_count))]
    edge_rng = Random(f"edges/{seed}")
    role_rng = Random(f"roles/{seed}")
    events = []
    for step in range(publications):
        if step % agent_count == 0:
            role_rng.shuffle(roles)
        events.append(Event(step, roles[step % agent_count], f"lot-{step:02d}", 1, _parents(topology, step, edge_rng)))
    deliverables = frozenset(events[step].artifact for step in range(5, publications, max(1, publications // 6)))
    return Plan(tuple(events), deliverables)


def placement_pair(plan: Plan, seed: int, scenario_id: str = "pair") -> tuple[Scenario, Scenario]:
    ancestors = plan.ancestors()
    counts = [0] * len(ancestors)
    for sources in ancestors:
        for root in sources:
            counts[root] += 1
    eligible = [step for step, count in enumerate(counts) if count >= 2]
    draw = Random(f"placement/{seed}").random()
    uniform, conditioned = int(draw * len(ancestors)), eligible[int(draw * len(eligible))]
    rng = Random(f"source/{seed}")
    quantities = tuple(rng.randint(1, 100) for _ in ancestors)
    cases = []
    for placement, fault in (("conditioned", conditioned), ("uniform", uniform)):
        origins = tuple(frozenset({fault}) if step == fault or fault in sources else frozenset()
                        for step, sources in enumerate(ancestors))
        family = Family.PROPAGATED if counts[fault] else Family.ISOLATED
        cases.append(Scenario(f"{scenario_id}-{placement}", family, seed, plan, quantities, (fault,), origins))
    return cases[0], cases[1]


@dataclass(frozen=True)
class Lot:
    quantity: int
    unit: str
    batch: int
    declared_version: int
    annotation_valid: bool

    def valid(self, expected_batch: int, expected_version: int) -> bool:
        return (self.quantity >= 0 and self.unit == "kg" and self.batch == expected_batch
                and self.declared_version == expected_version and self.annotation_valid)


@dataclass(frozen=True)
class Publication:
    step: int
    lot: Lot
    correction: str
    repairs: tuple[str, ...]
    defects: dict[str, frozenset[int]]

    @property
    def origins(self) -> frozenset[int]:
        return frozenset().union(*self.defects.values())


@dataclass(frozen=True)
class SemanticTrace:
    scenario: Scenario
    publications: tuple[Publication, ...]

    def readings(self, validator: str) -> tuple[int, ...]:
        if validator == "quantity_only":
            return tuple(publication.lot.quantity for publication in self.publications)
        if validator != "contract":
            raise ValueError(f"unknown validator {validator!r}")
        return tuple(0 if publication.lot.valid(self.scenario.seed, event.version) else -1
                     for publication, event in zip(self.publications, self.scenario.plan.events, strict=True))


def semantic_trace(seed: int, kind: str) -> SemanticTrace:
    injected_fields = {
        "quantity": ("quantity",), "unit_stale": ("unit", "stale"), "revision": ("revision",),
        "local_annotation": ("annotation",), "mixed": ("quantity", "unit", "revision"),
    }
    if kind not in injected_fields:
        raise ValueError(f"unknown semantic fault {kind!r}")
    base = make_plan("diamond", 4, 40, seed)
    origin = 4 * (1 + seed % 5)
    events = list(base.events)
    events[origin + 3] = replace(events[origin + 3], artifact=events[origin].artifact, version=2)
    plan = Plan(tuple(events), frozenset(events[event.step].artifact for event in base.events
                                        if event.artifact in base.deliverables))
    rng = Random(f"semantic/{seed}")
    quantities = tuple(rng.randint(1, 100) for _ in plan.events)
    publications: list[Publication] = []
    for event, source in zip(plan.events, quantities, strict=True):
        inherited: dict[str, frozenset[int]] = {}
        for parent in event.parents:
            for field, origins in publications[parent].defects.items():
                if field != "annotation":
                    inherited[field] = inherited.get(field, frozenset()) | origins

        correction = "none"
        repairs: tuple[str, ...] = ()
        if event.step == origin + 1:
            correction = "normalize_unit"
            if inherited.pop("unit", None):
                repairs = ("unit",)
        if event.step == origin + 2 or (event.step > origin + 3 and event.step % 9 == 0):
            correction = "refresh"
            repairs = tuple(sorted(inherited))
            inherited.clear()
        if event.step == origin:
            inherited.update({field: frozenset({origin}) for field in injected_fields[kind]})

        lot = Lot(-source if "quantity" in inherited else source, "box" if "unit" in inherited else "kg",
                  seed - int("stale" in inherited), event.version - int("revision" in inherited),
                  "annotation" not in inherited)
        publications.append(Publication(event.step, lot, correction, repairs, inherited))

    scenario = Scenario(f"semantic-{kind}-{seed}", Family.PROPAGATED, seed, plan, quantities, (origin,),
                        tuple(publication.origins for publication in publications))
    return SemanticTrace(scenario, tuple(publications))

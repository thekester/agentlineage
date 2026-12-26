from collections import defaultdict
from dataclasses import dataclass

from .monitoring import Validation
from .scenarios import Plan


RECOVERY_POLICIES = ("none", "global", "local", "targeted")


@dataclass(frozen=True)
class Recovery:
    active_steps: frozenset[int]
    withdrawn: frozenset[int]
    skipped: frozenset[int]
    inspections: int


def recover(
    plan: Plan, quantities: tuple[int, ...], slots: tuple[int, ...], policy: str, seed: str | int,
    validation: Validation = Validation(), latency: int = 0,
    *, intervene_at: int = 0, visible_plan: Plan | None = None,
) -> Recovery:
    if policy not in RECOVERY_POLICIES or min(latency, intervene_at) < 0:
        raise ValueError("unknown recovery policy or negative inspection timing")
    slot_set = set(slots)
    ancestors = (visible_plan or plan).ancestors() if policy == "targeted" else ()
    due: dict[int, list[int]] = defaultdict(list)
    available: set[int] = set()
    withdrawn: set[int] = set()
    skipped: set[int] = set()
    stopped_agents: set[str] = set()
    globally_stopped = False
    inspections = 0

    for clock in range(max(len(plan.events) + latency, intervene_at + 1)):
        if clock < len(plan.events):
            event = plan.events[clock]
            if globally_stopped or event.agent in stopped_agents or not available.issuperset(event.parents):
                skipped.add(clock)
            else:
                available.add(clock)
                if clock in slot_set:
                    due[max(clock + latency, intervene_at)].append(clock)

        for step in due.pop(clock, ()):
            inspections += 1
            if not validation.check(quantities[step], step, seed) or policy == "none":
                continue
            affected = {step}
            if policy == "global":
                globally_stopped = True
            elif policy == "local":
                stopped_agents.add(plan.events[step].agent)
            else:
                affected.update(later for later in available if step in ancestors[later])
            available.difference_update(affected)
            withdrawn.update(affected)

    heads = {plan.events[step].artifact: step for step in sorted(available)}
    return Recovery(frozenset(heads.values()), frozenset(withdrawn), frozenset(skipped), inspections)

from collections import defaultdict
from dataclasses import dataclass

from .interventions import InterventionPolicy
from .monitoring import Validation, periodic_slots
from .scenarios import Plan


RECOVERY_POLICIES = ("none", "global", "local", "targeted")
LEGACY_POLICIES = {"none": InterventionPolicy(False, False, False),
                   "global": InterventionPolicy(False, False),
                   "local": InterventionPolicy(True, False),
                   "targeted": InterventionPolicy(False, True)}


@dataclass(frozen=True)
class Recovery:
    active_steps: frozenset[int]
    withdrawn: frozenset[int]
    skipped: frozenset[int]
    inspections: int


@dataclass(frozen=True)
class PublicationRecord:
    clock: int
    state: str
    unavailable_parents: tuple[int, ...]


@dataclass(frozen=True)
class InspectionRecord:
    clock: int
    inspected_step: int
    alert: bool
    withdrawn: tuple[int, ...]
    stopped_agent: str | None


def matched_inspections(total: int, count: int, latency: int, seed: str | int) -> tuple[tuple[int, ...], int]:
    if total < 2 or latency < 0:
        raise ValueError("a first-half window and nonnegative latency are required")
    prefix = total // 2
    return periodic_slots(prefix, count, seed), prefix - 1 + latency


def recover(
    plan: Plan, quantities: tuple[int, ...], slots: tuple[int, ...], policy: str | InterventionPolicy, seed: str | int,
    validation: Validation = Validation(), latency: int = 0,
    *, intervene_at: int = 0, visible_plan: Plan | None = None,
    journal: list[PublicationRecord | InspectionRecord] | None = None,
) -> Recovery:
    intervention = LEGACY_POLICIES.get(policy) if isinstance(policy, str) else policy
    if intervention is None or min(latency, intervene_at) < 0:
        raise ValueError("unknown recovery policy or negative inspection timing")
    slot_set = set(slots)
    ancestors = (visible_plan or plan).ancestors() if intervention.withdraw_descendants else ()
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
            missing = tuple(parent for parent in event.parents if parent not in available)
            if globally_stopped:
                state = "global_stop"
            elif event.agent in stopped_agents:
                state = "agent_stopped"
            elif missing:
                state = "unavailable_input"
            else:
                state = "published"
            if state != "published":
                skipped.add(clock)
            else:
                available.add(clock)
                if clock in slot_set:
                    due[max(clock + latency, intervene_at)].append(clock)
            if journal is not None:
                journal.append(PublicationRecord(clock, state, missing))

        for step in due.pop(clock, ()):
            inspections += 1
            alert = validation.check(quantities[step], step, seed)
            affected = set()
            stopped = None
            if alert:
                if policy == "global":
                    globally_stopped = True
                if intervention.stop_agent:
                    author = plan.events[step].agent
                    if author not in stopped_agents:
                        stopped = author
                        stopped_agents.add(author)
                if intervention.withdraw_detected:
                    affected.add(step)
                if intervention.withdraw_descendants:
                    affected.update(later for later in available if step in ancestors[later])
                affected.intersection_update(available)
                available.difference_update(affected)
                withdrawn.update(affected)
            if journal is not None:
                journal.append(InspectionRecord(clock, step, alert, tuple(sorted(affected)), stopped))

    heads = {plan.events[step].artifact: step for step in sorted(available)}
    return Recovery(frozenset(heads.values()), frozenset(withdrawn), frozenset(skipped), inspections)

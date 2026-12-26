"""Evaluate controlled fault removals using the deterministic inventory simulator."""

from dataclasses import dataclass, replace
from itertools import combinations

from .scenarios import Scenario, execute


@dataclass(frozen=True)
class TaskOutcome:
    exact_deliverables: int
    required_deliverables: int
    invalid_active: int

    @property
    def task_success(self) -> bool:
        return self.exact_deliverables == self.required_deliverables


@dataclass(frozen=True)
class RepairTrial:
    removed_origins: tuple[int, ...]
    outcome: TaskOutcome


@dataclass(frozen=True)
class RepairEvaluation:
    observed: TaskOutcome
    clean_control: TaskOutcome
    repairs: tuple[RepairTrial, ...]
    minimal_repairs: tuple[tuple[int, ...], ...]

    @property
    def decisive_steps(self) -> tuple[int, ...]:
        return tuple(steps[0] for steps in self.minimal_repairs if len(steps) == 1)


def evaluate_repairs(case: Scenario) -> RepairEvaluation:
    heads = {event.artifact: event.step for event in case.plan.events}
    if not case.plan.deliverables or not case.plan.deliverables.issubset(heads):
        raise ValueError(f"{case.id}: task outcomes require declared, scheduled deliverables")
    deliverables = tuple(heads[artifact] for artifact in sorted(case.plan.deliverables))
    faults = tuple(sorted(set(case.faults)))
    clean = execute(replace(case, faults=()))

    def outcome(quantities: tuple[int, ...]) -> TaskOutcome:
        return TaskOutcome(sum(quantities[step] == clean[step] for step in deliverables), len(deliverables),
                           sum(quantities[step] < 0 for step in heads.values()))

    observed = outcome(execute(case))
    control = outcome(clean)
    trials = []
    minimal = []
    for size in range(1, len(faults) + 1):
        for removed in combinations(faults, size):
            removed_set = frozenset(removed)
            remaining = tuple(step for step in faults if step not in removed_set)
            result = outcome(execute(replace(case, faults=remaining))) if remaining else control
            trials.append(RepairTrial(removed, result))
            if not observed.task_success and result.task_success and not any(prior <= removed_set for prior in minimal):
                minimal.append(removed_set)
    return RepairEvaluation(observed, control, tuple(trials), tuple(tuple(sorted(steps)) for steps in minimal))

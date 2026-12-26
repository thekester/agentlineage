from collections import defaultdict
from dataclasses import dataclass
from random import Random
from statistics import mean

from .monitoring import (
    ATTRIBUTION_POLICIES, BUDGETS, INSPECTION_POLICIES, Observation,
    Validation, attribute, inspect, select_inspections,
)
from .recovery import RECOVERY_POLICIES, recover
from .scenarios import Scenario, execute


RECOVERY_BUDGET = 20
RECOVERY_LATENCY = 2
Metric = int | float | None


@dataclass(frozen=True)
class Measurement:
    experiment: str
    budget_pct: int
    policy: str
    scenario_id: str
    family: str
    seed: int
    metrics: dict[str, Metric]

    def row(self) -> dict:
        return {key: value for key, value in vars(self).items() if key != "metrics"} | self.metrics


def _ratio(numerator: int | float, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _detection(scenario: Scenario, observations: tuple[Observation, ...]) -> dict[str, Metric]:
    alerts = {observation.step for observation in observations if observation.alert}
    invalid = {step for step, origins in enumerate(scenario.origins) if origins}
    hits = alerts & invalid
    first_hits: dict[int, int] = {}
    for step in sorted(hits):
        for origin in scenario.origins[step]:
            first_hits.setdefault(origin, step)
    delays = [step - origin for origin, step in first_hits.items()]
    return {
        "inspections": len(observations),
        "alerts": len(alerts),
        "true_positives": len(hits),
        "false_positives": len(alerts - invalid),
        "false_negatives": len(invalid - alerts),
        "precision": _ratio(len(hits), len(alerts)),
        "recall": _ratio(len(hits), len(invalid)),
        "f1": _ratio(2 * len(hits), len(alerts) + len(invalid)),
        "false_alert_rate": _ratio(len(alerts - invalid), len(scenario.origins) - len(invalid)),
        "origin_recall": _ratio(len(first_hits), len(scenario.faults)),
        "detection_delay": mean(delays) if delays else None,
    }


def measure(
    scenario: Scenario, quantities: tuple[int, ...], validation: Validation,
) -> list[Measurement]:
    plan = scenario.plan
    seed = f"{scenario.seed}/{scenario.id}"
    results: list[Measurement] = []

    def record(experiment: str, budget: int, policy: str, metrics: dict[str, Metric]) -> None:
        results.append(Measurement(experiment, budget, policy, scenario.id, scenario.family, scenario.seed, metrics))

    for budget in BUDGETS:
        for policy in INSPECTION_POLICIES:
            slots = select_inspections(plan, policy, budget, seed)
            observations = inspect(quantities, slots, seed, validation)
            metrics = _detection(scenario, observations)
            record("C", budget, policy, metrics)
            if policy == "periodic" and budget in (20, 100):
                for attribution_policy in ATTRIBUTION_POLICIES:
                    predictions = attribute(plan, observations, attribution_policy, seed)
                    known = {step: source for step, source in predictions.items() if scenario.origins[step]}
                    hits = sum(source in scenario.origins[step] for step, source in known.items())
                    record("A", budget, attribution_policy, metrics | {
                        "attribution_accuracy": _ratio(hits, len(known)),
                        "attribution_precision": _ratio(hits, len(predictions)),
                        "attribution_hits": hits,
                        "attribution_trials": len(known),
                    })

    slots = select_inspections(plan, "periodic", RECOVERY_BUDGET, seed)
    valid_steps = {step for step, origins in enumerate(scenario.origins) if not origins}
    for policy in RECOVERY_POLICIES:
        recovery = recover(plan, quantities, slots, policy, seed, validation, RECOVERY_LATENCY)
        active_valid = recovery.active_steps & valid_steps
        remaining_invalid = len(recovery.active_steps - valid_steps)
        valid_artifacts = {plan.events[step].artifact for step in active_valid}
        record("B", RECOVERY_BUDGET, policy, {
            "inspections": recovery.inspections,
            "active_valid_artifacts": len(valid_artifacts),
            "remaining_invalid_artifacts": remaining_invalid,
            "valid_work_lost": len((recovery.withdrawn | recovery.skipped) & valid_steps),
            "false_quarantine_rate": _ratio(len(recovery.withdrawn & valid_steps), len(valid_steps)),
            "recovery_success": int(remaining_invalid == 0) if scenario.faults else None,
            "task_completion_rate": _ratio(len(plan.deliverables & valid_artifacts), len(plan.deliverables)),
        })
    return results


def run(scenarios: tuple[Scenario, ...], validation: Validation) -> tuple[dict[str, tuple[int, ...]], list[Measurement]]:
    traces = {scenario.id: execute(scenario) for scenario in scenarios}
    measurements = [
        measurement
        for scenario in scenarios
        for measurement in measure(scenario, traces[scenario.id], validation)
    ]
    return traces, measurements


def _interval(strata: dict[str, list[float]], replicates: int) -> dict:
    n = sum(map(len, strata.values()))
    if not n:
        return {"n": 0, "estimate": None, "ci_low": None, "ci_high": None}
    estimate = sum(map(sum, strata.values())) / n
    rng = Random(213)
    draws = sorted(
        sum(sum(rng.choices(values, k=len(values))) for values in strata.values() if values) / n
        for _ in range(replicates)
    )
    last = len(draws) - 1
    return {"n": n, "estimate": estimate, "ci_low": draws[round(last * .025)], "ci_high": draws[round(last * .975)]}


def summarize(measurements: list[Measurement], replicates: int) -> list[dict]:
    groups: dict[tuple, dict[str, list[float]]] = {}
    for row in measurements:
        for name, value in row.metrics.items():
            key = row.experiment, row.budget_pct, row.policy, name
            strata = groups.setdefault(key, defaultdict(list))
            if value is not None:
                strata[row.family].append(value)
    return [
        {"experiment": experiment, "budget_pct": budget, "policy": policy, "metric": metric}
        | _interval(strata, replicates)
        for (experiment, budget, policy, metric), strata in sorted(groups.items())
    ]


def compare(measurements: list[Measurement], replicates: int) -> list[dict]:
    by_policy: dict[tuple, dict[str, Measurement]] = defaultdict(dict)
    for row in measurements:
        by_policy[row.experiment, row.budget_pct, row.policy][row.scenario_id] = row

    specifications = [
        ("A", budget, "validated", baseline, "attribution_accuracy")
        for budget in (20, 100) for baseline in ("last_writer", "chronological")
    ] + [
        ("B", RECOVERY_BUDGET, "targeted", baseline, metric)
        for baseline in ("global", "local", "none")
        for metric in ("task_completion_rate", "remaining_invalid_artifacts", "recovery_success")
    ] + [
        ("C", budget, "graph", baseline, metric)
        for budget in BUDGETS for baseline in ("random", "periodic")
        for metric in ("recall", "origin_recall")
    ]
    results = []
    for experiment, budget, policy, baseline, metric in specifications:
        treatment = by_policy[experiment, budget, policy]
        control = by_policy[experiment, budget, baseline]
        strata: dict[str, list[float]] = defaultdict(list)
        for scenario_id, row in treatment.items():
            left = row.metrics[metric]
            right = control[scenario_id].metrics[metric]
            if left is not None and right is not None:
                strata[row.family].append(left - right)
        results.append({"experiment": experiment, "budget_pct": budget, "policy": policy,
                        "baseline": baseline, "metric": metric} | _interval(strata, replicates))
    return results

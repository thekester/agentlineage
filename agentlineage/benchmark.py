from collections import defaultdict
from dataclasses import dataclass
from random import Random
from statistics import mean

from .monitoring import (
    ATTRIBUTION_POLICIES, BUDGETS, INSPECTION_POLICIES, Observation,
    Validation, attribute, inspect, select_inspections,
)
from .recovery import RECOVERY_POLICIES, Recovery, recover
from .scenarios import Scenario, execute


RECOVERY_BUDGET = 20
RECOVERY_LATENCY = 2
RECOVERY_OUTCOMES = ("inspections", "valid_work_lost", "remaining_invalid_artifacts",
                     "task_completion_rate", "recovery_success")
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


@dataclass(frozen=True)
class AttributionTrial:
    step: int
    first: bool
    origins: frozenset[int]
    visible_origins: frozenset[int]
    inspected_before: bool
    observed_before: bool
    ever_inspected: bool

    @property
    def origin_count(self) -> int:
        return len(self.origins)


def attribution_trials(
    origins: tuple[frozenset[int], ...], observations: tuple[Observation, ...],
) -> tuple[AttributionTrial, ...]:
    scheduled = {observation.step for observation in observations}
    inspected: set[int] = set()
    flagged: set[int] = set()
    trials = []
    for observation in observations:
        step = observation.step
        roots = origins[step]
        if observation.alert:
            trials.append(AttributionTrial(step, not trials, roots, roots.intersection(flagged | {step}),
                                           bool(roots & inspected), bool(roots & flagged), bool(roots & scheduled)))
            flagged.add(step)
        inspected.add(step)
    return tuple(trials)


def score_attribution(trials: tuple[AttributionTrial, ...], predictions: dict[int, int]) -> dict[str, Metric]:
    true_alerts = [trial for trial in trials if trial.origins]
    available = [trial for trial in true_alerts if trial.visible_origins]
    unavailable = [trial for trial in true_alerts if not trial.visible_origins]
    never_inspected = [trial for trial in true_alerts if not trial.ever_inspected]

    def correct(selection) -> int:
        return sum(predictions.get(trial.step) in trial.origins for trial in selection)

    hits = correct(true_alerts)
    return {
        "attribution_accuracy": _ratio(hits, len(true_alerts)),
        "attribution_precision": _ratio(hits, len(predictions)),
        "attribution_hits": hits,
        "attribution_trials": len(true_alerts),
        "first_alert_accuracy": _ratio(correct(trials[:1]), len(trials[:1])),
        "subsequent_alert_accuracy": _ratio(correct(trials[1:]), len(trials[1:])),
        "origin_observed_rate": _ratio(len(available), len(true_alerts)),
        "prior_origin_observed_rate": _ratio(sum(trial.observed_before for trial in true_alerts), len(true_alerts)),
        "attribution_given_unobserved_origin": _ratio(correct(unavailable), len(unavailable)),
        "never_inspected_origin_accuracy": _ratio(correct(never_inspected), len(never_inspected)),
        "attribution_given_observed_origin": _ratio(correct(available), len(available)),
        "attribution_coverage": _ratio(len(predictions), len(trials)),
    }


def detection_metrics(scenario: Scenario, observations: tuple[Observation, ...]) -> dict[str, Metric]:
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


def recovery_metrics(scenario: Scenario, recovery: Recovery) -> dict[str, Metric]:
    valid_steps = {step for step, origins in enumerate(scenario.origins) if not origins}
    active_valid = recovery.active_steps & valid_steps
    remaining_invalid = len(recovery.active_steps - valid_steps)
    valid_artifacts = {scenario.plan.events[step].artifact for step in active_valid}
    return {
        "inspections": recovery.inspections,
        "active_valid_artifacts": len(valid_artifacts),
        "remaining_invalid_artifacts": remaining_invalid,
        "valid_work_lost": len((recovery.withdrawn | recovery.skipped) & valid_steps),
        "false_quarantine_rate": _ratio(len(recovery.withdrawn & valid_steps), len(valid_steps)),
        "recovery_success": int(remaining_invalid == 0) if scenario.faults else None,
        "task_completion_rate": _ratio(len(scenario.plan.deliverables & valid_artifacts), len(scenario.plan.deliverables)),
    }


def measure(
    scenario: Scenario, quantities: tuple[int, ...], validation: Validation,
    audit: list[dict] | None = None, *, attribution_only: bool = False,
) -> list[Measurement]:
    plan = scenario.plan
    seed = f"{scenario.seed}/{scenario.id}"
    results: list[Measurement] = []

    def record(experiment: str, budget: int, policy: str, metrics: dict[str, Metric]) -> None:
        results.append(Measurement(experiment, budget, policy, scenario.id, scenario.family, scenario.seed, metrics))

    for budget in ((20,) if attribution_only else BUDGETS):
        for policy in (("periodic",) if attribution_only else INSPECTION_POLICIES):
            slots = select_inspections(plan, policy, budget, seed)
            observations = inspect(quantities, slots, seed, validation)
            metrics = detection_metrics(scenario, observations)
            if not attribution_only:
                record("C", budget, policy, metrics)
            if policy == "periodic" and budget in (20, 100):
                trials = attribution_trials(scenario.origins, observations)
                predictions_by_policy = {name: attribute(plan, observations, name, seed) for name in ATTRIBUTION_POLICIES}
                predictions_by_policy["oracle_observed"] = {
                    trial.step: min(trial.visible_origins) for trial in trials if trial.visible_origins
                }
                for attribution_policy, predictions in predictions_by_policy.items():
                    record("A", budget, attribution_policy, metrics | score_attribution(trials, predictions))
                    if audit is not None:
                        for trial in trials:
                            prediction = predictions.get(trial.step)
                            audit.append({"scenario_id": scenario.id, "family": scenario.family, "budget_pct": budget,
                                          "policy": attribution_policy, "step": trial.step, "first_alert": trial.first,
                                          "origin_count": trial.origin_count, "origin_inspected_before": trial.inspected_before,
                                          "origin_observed_before": trial.observed_before,
                                          "origin_observed_by_alert": bool(trial.visible_origins),
                                          "origin_ever_inspected": trial.ever_inspected, "prediction": prediction,
                                          "correct": prediction in trial.origins})

    if attribution_only:
        return results
    slots = select_inspections(plan, "periodic", RECOVERY_BUDGET, seed)
    for policy in RECOVERY_POLICIES:
        recovery = recover(plan, quantities, slots, policy, seed, validation, RECOVERY_LATENCY)
        record("B", RECOVERY_BUDGET, policy, recovery_metrics(scenario, recovery))
    return results


def run(
    scenarios: tuple[Scenario, ...], validation: Validation,
    audit: list[dict] | None = None, *, attribution_only: bool = False,
) -> tuple[dict[str, tuple[int, ...]], list[Measurement]]:
    traces = {scenario.id: execute(scenario) for scenario in scenarios}
    measurements = [
        measurement
        for scenario in scenarios
        for measurement in measure(scenario, traces[scenario.id], validation, audit, attribution_only=attribution_only)
    ]
    return traces, measurements


def bootstrap_interval(strata: dict[str, list[float]], replicates: int, tail: float = .025) -> dict:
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
    return {"n": n, "estimate": estimate, "ci_low": draws[round(last * tail)], "ci_high": draws[round(last * (1 - tail))]}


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
        | bootstrap_interval(strata, replicates)
        for (experiment, budget, policy, metric), strata in sorted(groups.items())
    ]


def compare(measurements: list[Measurement], replicates: int) -> list[dict]:
    by_policy: dict[tuple, dict[str, Measurement]] = defaultdict(dict)
    for row in measurements:
        by_policy[row.experiment, row.budget_pct, row.policy][row.scenario_id] = row

    specifications = [
        ("A", budget, "validated", baseline, metric)
        for budget in (20, 100) for baseline in ("last_writer", "chronological")
        for metric in ("attribution_accuracy", "first_alert_accuracy", "subsequent_alert_accuracy",
                       "attribution_given_observed_origin", "attribution_given_unobserved_origin")
    ] + [
        ("B", RECOVERY_BUDGET, "targeted", baseline, metric)
        for baseline in ("global", "local", "none")
        for metric in RECOVERY_OUTCOMES
    ] + [
        ("C", budget, "graph", baseline, metric)
        for budget in BUDGETS for baseline in ("random", "periodic")
        for metric in ("recall", "origin_recall")
    ]
    results = []
    for experiment, budget, policy, baseline, metric in specifications:
        if (experiment, budget, policy) not in by_policy:
            continue
        treatment = by_policy[experiment, budget, policy]
        control = by_policy[experiment, budget, baseline]
        strata: dict[str, list[float]] = defaultdict(list)
        for scenario_id, row in treatment.items():
            left = row.metrics[metric]
            right = control[scenario_id].metrics[metric]
            if left is not None and right is not None:
                strata[row.family].append(left - right)
        results.append({"experiment": experiment, "budget_pct": budget, "policy": policy,
                        "baseline": baseline, "metric": metric} | bootstrap_interval(strata, replicates))
    return results

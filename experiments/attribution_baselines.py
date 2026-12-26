"""Compare causal-prefix origin rankings on the released attribution cohort."""

import argparse
from collections import defaultdict
from pathlib import Path
from platform import python_version
from statistics import mean, median_low
from time import perf_counter

from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.attribution_baselines import AttributionContext, RANKERS, rank_origins, ranking_scores
from agentlineage.benchmark import attribution_trials
from agentlineage.cluster_intervals import PairedCase, clustered_interval
from agentlineage.confirmation import SEEDS
from agentlineage.monitoring import inspect, select_inspections
from agentlineage.scenarios import DEFAULT_SEEDS, execute, generate_scenarios


ORACLE = "truth_oracle"
POLICIES = (*RANKERS, ORACLE)
BUDGET = 20


def _observe(case):
    seed = f"{case.seed}/{case.id}"
    slots = select_inspections(case.plan, "periodic", BUDGET, seed)
    observations = inspect(execute(case), slots, seed)
    return seed, observations


def _fit_time_prior():
    lags = []
    for case in generate_scenarios(seeds=DEFAULT_SEEDS):
        _, observations = _observe(case)
        lags.extend(trial.step - max(trial.origins) for trial in attribution_trials(case.origins, observations)
                    if trial.origins and not trial.visible_origins)
    return median_low(lags), len(lags)


def _rank_observed_alerts(parents, observations, seed, age):
    rankings = {}
    for index, observed in enumerate(observations):
        if observed.alert:
            context = AttributionContext(parents[:observed.step + 1], observations[:index + 1])
            rankings[observed.step] = (context, {policy: rank_origins(context, policy, seed, age=age) for policy in RANKERS})
    return rankings


def _case_rows(case, age: int):
    seed, observations = _observe(case)
    parents = tuple(event.parents for event in case.plan.events)
    predictions = _rank_observed_alerts(parents, observations, seed, age)
    trials = attribution_trials(case.origins, observations)
    covered = defaultdict(set)
    covered_top3 = defaultdict(set)
    alerts = []
    identity = {"case": case.id, "family": case.family, "seed": case.seed}
    for trial in trials:
        context, rankings = predictions[trial.step]
        for policy, ranking in (rankings | {ORACLE: tuple(sorted(trial.origins))}).items():
            scores = ranking_scores(context, ranking, trial.origins)
            if scores["top1"]:
                covered[policy].add(scores["prediction"])
            covered_top3[policy].update(trial.origins.intersection(ranking[:3]))
            alerts.append(identity | {"step": trial.step, "policy": policy,
                           "first_alert": trial.first, "true_alert": bool(trial.origins), "origin_count": trial.origin_count,
                           "observed_origin": bool(trial.visible_origins), "ranking": " ".join(map(str, ranking))} | scores)
    detected_origins = frozenset().union(*(trial.origins for trial in trials))
    scenarios = [
        identity | {"policy": policy, "injected_origins": len(case.faults),
         "detected_origins": len(detected_origins), "emitted_alerts": len(trials), "true_alerts": sum(bool(trial.origins) for trial in trials),
         "correct_origins": len(covered[policy]), "correct_origins_top3": len(covered_top3[policy]),
         "any_origin_attributed": int(bool(covered[policy])) if case.faults else None,
         "all_origins_attributed": int(len(covered[policy]) == len(case.faults)) if case.faults else None}
        for policy in POLICIES
    ]
    origins = [identity | {"policy": policy, "origin_step": origin, "detected": origin in detected_origins,
                          "correct_top1": origin in covered[policy], "correct_top3": origin in covered_top3[policy]}
               for policy in POLICIES for origin in case.faults]
    return alerts, scenarios, origins


def _summary(alerts, scenarios):
    groups = defaultdict(list)
    for row in alerts:
        groups[row["policy"], "all_emitted"].append(row)
        if row["first_alert"]:
            groups[row["policy"], "first_emitted"].append(row)
        if row["true_alert"]:
            groups[row["policy"], "true_alerts"].append(row)
            scope = "observed_origin" if row["observed_origin"] else "unobserved_origin"
            groups[row["policy"], scope].append(row)

    rows = []
    for (policy, scope), group in groups.items():
        distances = [row["origin_distance"] for row in group if row["origin_distance"] is not None]
        rows.append({"policy": policy, "scope": scope, "alerts": len(group),
                     "scenarios": len({row["case"] for row in group}), "top1_accuracy": mean(row["top1"] for row in group),
                     "top3_accuracy": mean(row["top3"] for row in group),
                     "mean_reciprocal_rank": mean(row["reciprocal_rank"] for row in group),
                     "attribution_coverage": mean(row["attributed"] for row in group), "distance_n": len(distances),
                     "mean_origin_distance": mean(distances) if distances else None})

    by_scope = defaultdict(list)
    for row in scenarios:
        by_scope["all", row["policy"]].append(row)
        by_scope[row["family"], row["policy"]].append(row)
    end_to_end = []
    for (family, policy), scope in by_scope.items():
        cases = [row for row in scope if row["injected_origins"]]
        total_origins = sum(row["injected_origins"] for row in cases)
        detected = sum(row["detected_origins"] for row in cases)
        reached = sum(row["correct_origins"] for row in cases)
        reached_top3 = sum(row["correct_origins_top3"] for row in cases)
        end_to_end.append({"family": family, "policy": policy, "scenarios": len(scope),
                           "faulty_scenarios": len(cases), "injected_origins": total_origins,
                           "origins_ever_detected": detected, "undetected_origins": total_origins - detected,
                           "origin_detection_rate": detected / total_origins if total_origins else None,
                           "scenarios_without_alert": sum(not case["emitted_alerts"] for case in cases),
                           "scenarios_without_true_alert": sum(not case["true_alerts"] for case in cases),
                           "correct_origins": reached, "origin_end_to_end_rate": reached / total_origins if total_origins else None,
                           "correct_origins_top3": reached_top3, "origin_end_to_end_top3_rate": reached_top3 / total_origins if total_origins else None,
                           "detected_origins_without_top1_attribution": detected - reached,
                           "scenarios_with_any_correct_origin": sum(row["any_origin_attributed"] for row in cases),
                           "any_origin_scenario_rate": mean(row["any_origin_attributed"] for row in cases) if cases else None,
                           "all_origins_scenario_rate": mean(row["all_origins_attributed"] for row in cases) if cases else None})
    return rows, end_to_end


def _paired(alerts, scenarios, replicates):
    groups = defaultdict(list)
    for row in alerts:
        if row["true_alert"] and not row["observed_origin"]:
            groups["unobserved_alert_top1", row["case"], row["family"], row["seed"], row["policy"]].append(row["top1"])
    for row in scenarios:
        if row["injected_origins"]:
            groups["any_origin_scenario_rate", row["case"], row["family"], row["seed"], row["policy"]].append(row["any_origin_attributed"])
    rows = []
    for policy in RANKERS:
        if policy == "earliest_ancestor":
            continue
        for endpoint in ("unobserved_alert_top1", "any_origin_scenario_rate"):
            differences = []
            for (metric, case, family, seed, name), baseline in groups.items():
                if metric == endpoint and name == policy:
                    treatment = groups[metric, case, family, seed, "earliest_ancestor"]
                    differences.append(PairedCase(seed, family, mean(treatment) - mean(baseline)))
            paired = tuple(differences)
            ordinary = clustered_interval(paired, "seed", replicates)
            adjusted = clustered_interval(paired, "seed", replicates, .025 / (len(RANKERS) - 1))
            rows.append({"metric": endpoint, "treatment": "earliest_ancestor", "baseline": policy}
                        | ordinary | {"adjusted_ci_low": adjusted["ci_low"], "adjusted_ci_high": adjusted["ci_high"],
                                      "adjusted_comparisons": len(RANKERS) - 1})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap", type=int, default=10_000)
    args = parser.parse_args()
    if args.output.exists() or args.bootstrap < 1:
        parser.error("use a new output directory and positive bootstrap count")
    started = perf_counter()
    age, training_alerts = _fit_time_prior()
    alerts, scenarios, origins = [], [], []
    for case in generate_scenarios(seeds=tuple(SEEDS)):
        emissions, outcomes, fault_outcomes = _case_rows(case, age)
        alerts.extend(emissions)
        scenarios.extend(outcomes)
        origins.extend(fault_outcomes)
    summaries, end_to_end = _summary(alerts, scenarios)
    paired = _paired(alerts, scenarios, args.bootstrap)
    with publish_directory(args.output) as stage:
        write_csv(stage / "alerts.csv", alerts)
        write_csv(stage / "scenarios.csv", scenarios)
        write_csv(stage / "origins.csv", origins)
        write_csv(stage / "ranking_summary.csv", summaries)
        write_csv(stage / "end_to_end.csv", end_to_end)
        write_csv(stage / "paired_differences.csv", paired)
        write_json(stage / "metadata.json", {"classification": "post_hoc_exploratory", "seeds": SEEDS,
                   "development_seeds": DEFAULT_SEEDS, "time_prior_age": age, "time_prior_training_alerts": training_alerts,
                   "budget_percent": BUDGET, "validator": "perfect", "bootstrap_replicates": args.bootstrap,
                   "bootstrap_unit": "seed", "multiplicity": "Bonferroni within endpoint",
                   "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Scored {len(alerts)} alert-policy pairs and {len(scenarios)} scenario-policy pairs")


if __name__ == "__main__":
    main()

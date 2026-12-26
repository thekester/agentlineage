"""Replay historical cases to distinguish origin attribution from a decisive task repair."""

import argparse
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from platform import python_version
from time import perf_counter

from agentlineage.artifacts import publish_directory, write_csv, write_json, write_jsonl
from agentlineage.attribution_baselines import RANKERS
from agentlineage.benchmark import attribution_trials
from agentlineage.cluster_intervals import PairedCase, clustered_interval
from agentlineage.confirmation import SEEDS
from agentlineage.repair_attribution import evaluate_repairs
from agentlineage.scenarios import generate_scenarios
from experiments.attribution_baselines import BUDGET, _fit_time_prior, _observe, _rank_observed_alerts


def _case_rows(case, prior_age):
    identity = {"case": case.id, "family": case.family, "seed": case.seed}
    seed, observations = _observe(case)
    parents = tuple(event.parents for event in case.plan.events)
    ranked = _rank_observed_alerts(parents, observations, seed, prior_age)
    repairs = evaluate_repairs(case)
    trials = attribution_trials(case.origins, observations)
    decisive = frozenset(repairs.decisive_steps)
    detected = frozenset().union(*(trial.origins for trial in trials))
    alerts = []
    for trial in trials:
        context, predictions = ranked[trial.step]
        authors = {case.plan.events[origin].agent for origin in trial.origins}
        decisive_here = trial.origins & decisive
        for policy, ranking in predictions.items():
            prediction = ranking[0] if ranking else None
            author = case.plan.events[prediction].agent if prediction is not None else None
            alerts.append(identity | {"policy": policy, "alert_step": trial.step, "decision_step": context.alert,
                          "candidates": len(ranking), "ranking": " ".join(map(str, ranking)),
                          "prediction": prediction, "predicted_author": author,
                          "true_alert": bool(trial.origins), "alert_has_decisive_origin": bool(decisive_here),
                          "exact_origin_hit": prediction in trial.origins,
                          "author_hit": author in authors, "decisive_origin_hit": prediction in decisive_here})
    repair_record = identity | {"fault_steps": case.faults, "detected_origins": sorted(detected),
                                "decisive_steps": repairs.decisive_steps, "minimal_repairs": repairs.minimal_repairs,
                                "any_single_repair_detected": bool(detected & decisive),
                                "observed": asdict(repairs.observed) | {"task_success": repairs.observed.task_success},
                                "clean_control": asdict(repairs.clean_control) | {"task_success": repairs.clean_control.task_success},
                                "repair_trials": [{"removed_origins": trial.removed_origins} | asdict(trial.outcome)
                                                  | {"task_success": trial.outcome.task_success} for trial in repairs.repairs]}
    return repair_record, alerts


def _summaries(repairs, alerts, replicates):
    hits = {(row["case"], row["policy"]) for row in alerts if row["decisive_origin_hit"]}
    cases = defaultdict(list)
    by_policy = defaultdict(list)
    for row in repairs:
        cases["all"].append(row)
        cases[row["family"]].append(row)
    for row in alerts:
        by_policy["all", row["policy"]].append(row)
        by_policy[row["family"], row["policy"]].append(row)
    cohort, rankings = [], []
    for scope, rows in cases.items():
        failed = [row for row in rows if not row["observed"]["task_success"]]
        single = [row for row in failed if row["decisive_steps"]]
        cohort.append({"family": scope, "cases": len(rows), "seed_blocks": len({row["seed"] for row in rows}),
                       "faulty_cases": sum(bool(row["fault_steps"]) for row in rows),
                       "exact_task_failures": len(failed), "failed_cases_with_single_repair": len(single),
                       "failed_cases_requiring_joint_repair": sum(bool(row["minimal_repairs"]) and not row["decisive_steps"] for row in failed),
                       "single_repair_cases_detected": sum(row["any_single_repair_detected"] for row in single),
                       "successful_cases_with_invalid_active": sum(row["observed"]["task_success"] and row["observed"]["invalid_active"] > 0 for row in rows)})
        for policy in RANKERS:
            policy_alerts = by_policy[scope, policy]
            true_alerts = [row for row in policy_alerts if row["true_alert"]]
            decisive_alerts = [row for row in policy_alerts if row["alert_has_decisive_origin"]]
            case_scores = tuple(PairedCase(row["seed"], row["family"], int((row["case"], policy) in hits)) for row in single)
            interval = (clustered_interval(case_scores, "seed", replicates) if case_scores else
                        {"n": 0, "clusters": 0, "estimate": None, "ci_low": None, "ci_high": None})
            rankings.append({"family": scope, "policy": policy, "alerts": len(policy_alerts),
                             "ranked_alerts": sum(row["candidates"] > 0 for row in policy_alerts),
                             "true_alerts": len(true_alerts), "exact_origin_hits": sum(row["exact_origin_hit"] for row in true_alerts),
                             "author_hits": sum(row["author_hit"] for row in true_alerts), "decisive_alerts": len(decisive_alerts),
                             "decisive_alert_hits": sum(row["decisive_origin_hit"] for row in decisive_alerts),
                             "decisive_cases_hit": sum(row.value for row in case_scores),
                             "decisive_cases_eligible": interval["n"], "bootstrap_seed_blocks": interval["clusters"],
                             "decisive_case_end_to_end_rate": interval["estimate"],
                             "decisive_case_ci_low": interval["ci_low"], "decisive_case_ci_high": interval["ci_high"]})
    return cohort, rankings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap", type=int, default=10_000)
    args = parser.parse_args()
    if args.output.exists() or args.bootstrap < 1:
        parser.error("use a new output directory and positive bootstrap count")
    started = perf_counter()
    prior_age, training_alerts = _fit_time_prior()
    repairs, alerts = [], []
    for case in generate_scenarios(seeds=tuple(SEEDS)):
        repair, alert_rows = _case_rows(case, prior_age)
        repairs.append(repair)
        alerts.extend(alert_rows)
    cohort, rankings = _summaries(repairs, alerts, args.bootstrap)
    with publish_directory(args.output) as stage:
        write_jsonl(stage / "repairs.jsonl", repairs)
        write_csv(stage / "alerts.csv", alerts)
        write_csv(stage / "cohort.csv", cohort)
        write_csv(stage / "attribution.csv", rankings)
        write_json(stage / "metadata.json", {"classification": "post_hoc_exploratory", "seeds": SEEDS,
                   "cases": len(repairs), "budget_percent": BUDGET, "validator": "perfect", "time_prior_age": prior_age,
                   "time_prior_training_alerts": training_alerts, "bootstrap_replicates": args.bootstrap,
                   "bootstrap_unit": "seed", "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Audited controlled repairs on {len(repairs)} historical cases")


if __name__ == "__main__":
    main()

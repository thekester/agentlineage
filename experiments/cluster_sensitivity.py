"""Sensitivity of existing AgentLineage contrasts to the resampling unit."""

import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path
from statistics import mean

from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.cluster_intervals import PairedCase, clustered_interval
from agentlineage.scenarios import Family
from experiments.factorial_recovery import paired_effects
from experiments.factorial_replication import CASES_PER_SEED_FAMILY, PRIMARY, SEEDS, TAIL


ATTRIBUTION = Path("results/confirmation-r1/confirm-attribution/scenario_metrics.csv")
RECOVERY = Path("results/confirmation-r1/confirm-recovery/equal_cost.csv")
FACTORIAL = Path("results/factorial-recovery/scenarios.csv")
REPLICATION = Path("results/factorial-preregistered/scenario_outcomes.csv")
UNITS = ("scenario_stratified", "seed", "family")


def _read(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _index(rows, case_key):
    groups = defaultdict(dict)
    for row in rows:
        case, policy = row[case_key], row["policy"]
        if policy in groups[case]:
            raise ValueError(f"duplicate policy {policy} for case {case}")
        groups[case][policy] = row
    return groups


def _historical_contrasts():
    attribution = _index((row for row in _read(ATTRIBUTION) if row["experiment"] == "A" and row["budget_pct"] == "20"),
                         "scenario_id")
    recovery = _index(_read(RECOVERY), "case")
    if len(attribution) != 250 or set(attribution) != set(recovery):
        raise ValueError("unexpected historical cohort")

    cases = defaultdict(list)
    for case, values in attribution.items():
        baseline, treatment = values["validated"], values["chronological"]
        seed, family = int(treatment["seed"]), treatment["family"]
        key = "attribution_given_unobserved_origin"
        if bool(treatment[key]) != bool(baseline[key]):
            raise ValueError(f"asymmetric attribution eligibility for {case}")
        if treatment[key]:
            cases["chronological_unobserved"].append(PairedCase(seed, family, float(treatment[key]) - float(baseline[key])))
        local, targeted = recovery[case]["local"], recovery[case]["targeted"]
        if any(row["family"] != family or row["inspections"] != "8" for row in (local, targeted)):
            raise ValueError(f"inconsistent historical recovery pair for {case}")
        for endpoint, metric in (("targeted_completion", "task_completion_rate"),
                                 ("targeted_residual", "remaining_invalid_artifacts")):
            cases[endpoint].append(PairedCase(seed, family, float(targeted[metric]) - float(local[metric])))
    return cases


def _factorial_contrasts(path, expected_cases, endpoints):
    cases = defaultdict(list)
    indexed = _index(_read(path), "case")
    if len(indexed) != expected_cases:
        raise ValueError("unexpected factorial cohort")
    for values in indexed.values():
        ordered = [values[policy] for policy in ("local", "local_with_descendants", "withdraw_only", "targeted")]
        seed, family = int(ordered[0]["seed"]), ordered[0]["family"]
        if any(row["family"] != family or int(row["seed"]) != seed or row["inspections"] != "8" for row in ordered):
            raise ValueError(f"inconsistent factorial case {ordered[0]['case']}")
        for endpoint, metric, contrast in endpoints:
            effect = paired_effects(*(float(row[metric]) for row in ordered))[contrast]
            cases[endpoint].append(PairedCase(seed, family, effect))
    return cases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap", type=int, default=10_000)
    parser.add_argument("--replication", action="store_true", help="Reanalyze the published prospective replication")
    args = parser.parse_args()
    if args.output.exists() or args.bootstrap < 1:
        parser.error("use a new output directory and positive bootstrap count")

    if args.replication:
        expected = {(seed, family.value): CASES_PER_SEED_FAMILY for seed in SEEDS for family in Family}
        contrasts = _factorial_contrasts(REPLICATION, sum(expected.values()), [item[:3] for item in PRIMARY])
        if any(Counter((case.seed, case.family) for case in cases) != expected for cases in contrasts.values()):
            raise ValueError("replication results differ from the frozen seed-by-family counts")
        tests = {endpoint: (direction, threshold) for endpoint, _, _, direction, threshold in PRIMARY}
        inputs, adjusted_tail = (REPLICATION,), TAIL
    else:
        endpoints = (
            ("continuation_completion", "task_completion_rate", "continue_agent_main"),
            ("descendants_residual_continuing", "remaining_invalid_artifacts", "withdraw_with_agent_continuing"),
            ("interaction_residual", "remaining_invalid_artifacts", "interaction"),
        )
        contrasts = _historical_contrasts() | _factorial_contrasts(FACTORIAL, 250, endpoints)
        tests = {"chronological_unobserved": ("above", 0), "targeted_completion": ("above", 0),
                 "targeted_residual": ("below", .10)}
        inputs, adjusted_tail = (ATTRIBUTION, RECOVERY, FACTORIAL), .05 / 3
    intervals, omitted, blocks = [], [], []
    for endpoint, cases in contrasts.items():
        paired = tuple(cases)
        for unit in UNITS:
            result = clustered_interval(paired, unit, args.bootstrap)
            if endpoint in tests:
                direction, threshold = tests[endpoint]
                adjusted = result if adjusted_tail == .025 else clustered_interval(paired, unit, args.bootstrap, adjusted_tail)
                bound = adjusted["ci_low"] if direction == "above" else adjusted["ci_high"]
                passes = bound > threshold if direction == "above" else bound < threshold
                if args.replication:
                    result.update(frozen_margin=threshold, adjusted_bound=bound, passes_frozen_rule=passes)
                else:
                    result.update(historical_margin=threshold, adjusted_bound=bound, passes_historical_rule=passes)
            intervals.append({"endpoint": endpoint, "resampling_unit": unit} | result)
        for unit in ("seed", "family"):
            for cluster in sorted({getattr(case, unit) for case in cases}):
                kept = [case.value for case in cases if getattr(case, unit) != cluster]
                members = [case.value for case in cases if getattr(case, unit) == cluster]
                omitted.append({"endpoint": endpoint, "omitted_unit": unit, "omitted_block": cluster,
                                "n": len(kept), "estimate": mean(kept)})
                blocks.append({"endpoint": endpoint, "unit": unit, "block": cluster, "n": len(members), "estimate": mean(members)})

    with publish_directory(args.output) as stage:
        write_csv(stage / "intervals.csv", intervals)
        write_csv(stage / "leave_one_out.csv", omitted)
        write_csv(stage / "block_means.csv", blocks)
        write_json(stage / "metadata.json", {"classification": "retrospective_resampling_sensitivity",
                   "bootstrap_replicates": args.bootstrap, "inputs": [str(path) for path in inputs]})
    print(f"Wrote {len(intervals)} intervals with alternative resampling units")


if __name__ == "__main__":
    main()

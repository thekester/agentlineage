"""Exploratory four-way replay of the released eight-inspection recovery cohort."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import asdict
from itertools import combinations
from math import isclose, isfinite
from pathlib import Path
from platform import python_version
from statistics import mean
from time import perf_counter

from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.benchmark import RECOVERY_LATENCY, RECOVERY_OUTCOMES, recovery_metrics
from agentlineage.cluster_intervals import PairedCase, clustered_interval
from agentlineage.confirmation import SEEDS
from agentlineage.interventions import FACTORIAL_POLICIES
from agentlineage.monitoring import Validation
from agentlineage.recovery import InspectionRecord, matched_inspections, recover
from agentlineage.scenarios import execute, generate_scenarios


REPOSITORY = Path(__file__).resolve().parents[1]
PUBLISHED = REPOSITORY / "results" / "confirmation-r1" / "confirm-recovery" / "equal_cost.csv"
INSPECTIONS = 8
POLICY_ORDER = ("local", "local_with_descendants", "withdraw_only", "targeted")
POLICY_PAIRS = tuple(combinations(POLICY_ORDER, 2))
LOWER_IS_BETTER = {"inspections", "valid_work_lost", "remaining_invalid_artifacts"}
RELEASED_METRICS = (*RECOVERY_OUTCOMES, "active_valid_artifacts", "false_quarantine_rate")


def paired_effects(local, stopped_with_descendants, continued, targeted) -> dict[str, float]:
    continuity_without = continued - local
    continuity_with = targeted - stopped_with_descendants
    descendants_stopped = stopped_with_descendants - local
    descendants_continued = targeted - continued
    return {
        "continue_agent_main": (continuity_without + continuity_with) / 2,
        "withdraw_descendants_main": (descendants_stopped + descendants_continued) / 2,
        "interaction": descendants_continued - descendants_stopped,
        "continue_without_descendants": continuity_without,
        "continue_with_descendants": continuity_with,
        "withdraw_with_agent_stop": descendants_stopped,
        "withdraw_with_agent_continuing": descendants_continued,
        "targeted_minus_local": targeted - local,
    }


def _published_parity(rows) -> int:
    with PUBLISHED.open(encoding="utf-8", newline="") as handle:
        released = list(csv.DictReader(handle))
    published = {(row["case"], row["policy"]): row for row in released}
    if len(published) != len(released):
        raise ValueError("duplicate recovery keys in the released comparison")
    count = 0
    for row in rows:
        if row["policy"] not in ("local", "targeted"):
            continue
        original = published[row["case"], row["policy"]]
        if original["family"] != row["family"] or int(original["decision_barrier"]) != row["decision_clock"]:
            raise ValueError(f"released scenario metadata differs for {row['case']}/{row['policy']}")
        for metric in RELEASED_METRICS:
            expected, actual = original[metric], row[metric]
            if expected == "" and actual is None:
                continue
            if actual is None or expected == "" or not isclose(float(expected), actual, rel_tol=0, abs_tol=1e-12):
                raise ValueError(f"released recovery result differs for {row['case']}/{row['policy']}/{metric}")
        count += 1
    if count != len(published):
        raise ValueError("factorial rows do not cover the full released cohort")
    return count


def _observations(journal):
    return tuple((record.clock, record.inspected_step, record.alert)
                 for record in journal if isinstance(record, InspectionRecord))


def _direction(metric, difference):
    improvement = -difference if metric in LOWER_IS_BETTER else difference
    return "win" if improvement > 0 else "loss" if improvement < 0 else "tie"


def _degradations(cells):
    losses = []
    for baseline, candidate in POLICY_PAIRS:
        for metric in RECOVERY_OUTCOMES:
            before, after = cells[baseline][metric], cells[candidate][metric]
            if before is not None and after is not None and _direction(metric, after - before) == "loss":
                losses.append({"baseline": baseline, "candidate": candidate, "metric": metric,
                               "baseline_value": before, "candidate_value": after, "difference": after - before})
    return losses


def _scenario_replay(case, validation: Validation = Validation()):
    key = f"{case.seed}/{case.id}"
    slots, barrier = matched_inspections(len(case.plan.events), INSPECTIONS, RECOVERY_LATENCY, key)
    quantities = execute(case)
    outcomes, journals, cells = {}, {}, {}
    for name in POLICY_ORDER:
        policy = FACTORIAL_POLICIES[name]
        journal = []
        outcome = recover(case.plan, quantities, slots, policy, key, validation, latency=RECOVERY_LATENCY,
                          intervene_at=barrier, journal=journal)
        if outcome.inspections != INSPECTIONS:
            raise RuntimeError(f"unequal realized cost for {case.id}/{name}")
        outcomes[name], journals[name] = outcome, journal
        cells[name] = {"case": case.id, "family": case.family, "seed": case.seed, "policy": name,
                       "has_fault": bool(case.faults), "decision_clock": barrier} | asdict(policy) | recovery_metrics(case, outcome)
    observations = _observations(journals["local"])
    if any(_observations(journal) != observations for journal in journals.values()):
        raise RuntimeError(f"validation outcomes or delivery timing differ across arms for {case.id}")
    for name in ("local", "targeted"):
        legacy_journal = []
        legacy = recover(case.plan, quantities, slots, name, key, validation, latency=RECOVERY_LATENCY,
                         intervene_at=barrier, journal=legacy_journal)
        if (legacy, legacy_journal) != (outcomes[name], journals[name]):
            raise RuntimeError(f"legacy recovery differs for {case.id}/{name}")
    losses = _degradations(cells)
    rows = list(cells.values())
    if not losses:
        return rows, None
    return rows, {
        "case": case.id, "family": case.family, "seed": case.seed, "faults": case.faults,
        "inspection_slots": slots, "decision_clock": barrier, "validation_latency": RECOVERY_LATENCY,
        "validator": asdict(validation), "deliverables": sorted(case.plan.deliverables),
        "observations": [{"clock": clock, "step": step, "alert": alert} for clock, step, alert in observations],
        "degradations": losses,
        "events": [asdict(event) | {"source_quantity": case.source_quantities[event.step],
                                  "quantity": quantities[event.step], "origins": sorted(case.origins[event.step])}
                   for event in case.plan.events],
        "runs": {
            name: {"metrics": cells[name], "active_steps": sorted(outcomes[name].active_steps),
                   "invalid_active": sorted(step for step in outcomes[name].active_steps if case.origins[step]),
                   "withdrawn": sorted(outcomes[name].withdrawn), "skipped": sorted(outcomes[name].skipped),
                   "journal": [asdict(record) | {"type": "inspection" if isinstance(record, InspectionRecord)
                                                else "publication"} for record in journals[name]]}
            for name in POLICY_ORDER
        },
    }


def paired_cells(rows):
    cases = defaultdict(dict)
    for row in rows:
        case, policy = row["case"], row["policy"]
        if policy not in POLICY_ORDER or policy in cases[case]:
            raise ValueError(f"{case}: unknown or duplicate arm {policy}")
        cases[case][policy] = row
    if not cases:
        raise ValueError("no paired factorial observations")
    for case, arms in sorted(cases.items()):
        missing = set(POLICY_ORDER) - arms.keys()
        if missing:
            raise ValueError(f"{case}: missing arms {', '.join(sorted(missing))}")
        ordered = tuple(arms[name] for name in POLICY_ORDER)
        for field in ("family", "seed", "has_fault"):
            if len({row[field] for row in ordered}) != 1:
                raise ValueError(f"{case}: inconsistent {field} across paired arms")
        for row in ordered:
            for metric in RECOVERY_OUTCOMES:
                value = row.get(metric)
                applicable = metric != "recovery_success" or row["has_fault"]
                valid = isinstance(value, (int, float)) and isfinite(value) if applicable else value is None
                if metric not in row or not valid:
                    raise ValueError(f"{case}/{row['policy']}: missing, invalid or inapplicable {metric}")
        yield ordered


def _summaries(rows, replicates):
    scopes = defaultdict(list)
    for four in paired_cells(rows):
        scopes["all"].append(four)
        scopes[four[0]["family"]].append(four)
    effects, means, directions = [], [], []
    contrast_names = tuple(paired_effects(0, 0, 0, 0))
    for family, pairs in scopes.items():
        eligible = {metric: [four for four in pairs if four[0][metric] is not None] for metric in RECOVERY_OUTCOMES}
        comparisons = len(contrast_names) * sum(bool(group) for group in eligible.values())
        tail = .05 / (2 * comparisons)
        for metric, group in eligible.items():
            zeros = {"n": len(group), "ineligible": len(pairs) - len(group)}
            observations = defaultdict(list)
            counts = {pair: Counter() for pair in POLICY_PAIRS}
            for four in group:
                values = {row["policy"]: row[metric] for row in four}
                for name, effect in paired_effects(*(values[policy] for policy in POLICY_ORDER)).items():
                    observations[name].append(PairedCase(four[0]["seed"], four[0]["family"], effect))
                for baseline, candidate in POLICY_PAIRS:
                    counts[baseline, candidate][_direction(metric, values[candidate] - values[baseline])] += 1
            for contrast in contrast_names:
                cases = tuple(observations[contrast])
                if cases:
                    interval = clustered_interval(cases, "seed", replicates)
                    adjusted = clustered_interval(cases, "seed", replicates, tail)
                else:
                    interval = {"clusters": 0, "estimate": None, "ci_low": None, "ci_high": None}
                    adjusted = interval
                effects.append({"family": family, "metric": metric, "contrast": contrast} | zeros | interval
                               | {"adjusted_ci_low": adjusted["ci_low"], "adjusted_ci_high": adjusted["ci_high"],
                                  "adjusted_comparisons": comparisons, "adjusted_tail": tail})
            for index, policy in enumerate(POLICY_ORDER):
                values = [four[index][metric] for four in group]
                means.append({"family": family, "policy": policy, "metric": metric, "estimate": mean(values) if values else None} | zeros)
            for (baseline, candidate), count in counts.items():
                directions.append({"family": family, "metric": metric, "baseline": baseline, "candidate": candidate,
                                   "wins": count["win"], "ties": count["tie"], "losses": count["loss"]} | zeros)
    return effects, means, directions


def _write_case(stage: Path, case: dict) -> None:
    key = case["case"]
    write_json(stage / f"{key}.json", case)
    lines = [f"# {key} dependency graph", "", "Arrows link exact input versions to their consumers.", "",
             "```mermaid", "flowchart LR"]
    for event in case["events"]:
        step = event["step"]
        lines.append(f'  n{step}["{step} · {event["artifact"]} v{event["version"]} · {event["agent"]}"]')
        lines.extend(f"  n{parent} --> n{step}" for parent in event["parents"])
        if step in case["faults"]:
            lines.append(f"  class n{step} fault;")
    lines.extend(("  classDef fault fill:#fed7aa,stroke:#9a3412;", "```", ""))
    (stage / f"{key}.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def write_replay(stage, rows, degradations, effects, means, directions):
    write_csv(stage / "scenarios.csv", rows)
    write_csv(stage / "effects.csv", effects)
    write_csv(stage / "policy_means.csv", means)
    write_csv(stage / "directions.csv", directions)
    write_csv(stage / "degradation_index.csv", [
        {"case": case["case"], "family": case["family"], "seed": case["seed"],
         "trace": f"degradation-cases/{case['case']}.json"} | loss
        for case in degradations for loss in case["degradations"]
    ])
    traces = stage / "degradation-cases"
    traces.mkdir()
    for case in degradations:
        _write_case(traces, case)


def replay_cases(cohort, validation=Validation()):
    rows, degradations = [], []
    for case in cohort:
        four, degradation = _scenario_replay(case, validation)
        rows.extend(four)
        if degradation:
            degradations.append(degradation)
    return rows, degradations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap", type=int, default=10_000)
    args = parser.parse_args()
    if args.output.exists() or args.bootstrap < 1:
        parser.error("use a new output directory and positive bootstrap count")
    started = perf_counter()
    rows, degradations = replay_cases(generate_scenarios(seeds=tuple(SEEDS)))
    parity = _published_parity(rows)
    effects, means, directions = _summaries(rows, args.bootstrap)
    with publish_directory(args.output) as stage:
        write_replay(stage, rows, degradations, effects, means, directions)
        write_json(stage / "metadata.json", {"classification": "post_hoc_exploratory", "source_commit": "10f9707d5fc94712708c1d318402e35719d47556",
                   "seeds": SEEDS, "scenarios": len(rows) // len(FACTORIAL_POLICIES), "rows": len(rows),
                   "inspections": INSPECTIONS, "validation_latency": RECOVERY_LATENCY, "validator": "perfect",
                   "bootstrap_replicates": args.bootstrap, "bootstrap_unit": "seed", "multiplicity": "Bonferroni within scope",
                   "published_rows_verified": parity, "trace_equivalences_verified": 2 * len(rows) // len(POLICY_ORDER),
                   "degradation_cases": len(degradations), "degradations": sum(len(case["degradations"]) for case in degradations),
                   "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Wrote {len(rows)} factorial outcomes and {len(degradations)} complete degradation traces to {args.output}")


if __name__ == "__main__":
    main()

"""Exploratory four-way replay of the released eight-inspection recovery cohort."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import asdict
from math import isclose
from pathlib import Path
from platform import python_version
from statistics import mean
from time import perf_counter

from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.benchmark import RECOVERY_LATENCY, RECOVERY_OUTCOMES, bootstrap_interval, recovery_metrics
from agentlineage.confirmation import SEEDS
from agentlineage.interventions import FACTORIAL_POLICIES
from agentlineage.recovery import InspectionRecord, matched_inspections, recover
from agentlineage.scenarios import execute, generate_scenarios


REPOSITORY = Path(__file__).resolve().parents[1]
PUBLISHED = REPOSITORY / "results" / "confirmation-r1" / "confirm-recovery" / "equal_cost.csv"
INSPECTIONS = 8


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
        published = {(row["case"], row["policy"]): row for row in csv.DictReader(handle)}
    count = 0
    for row in rows:
        if row["policy"] not in ("local", "targeted"):
            continue
        original = published[row["case"], row["policy"]]
        for metric in RECOVERY_OUTCOMES:
            expected, actual = original[metric], row[metric]
            if expected == "" and actual is None:
                continue
            if actual is None or expected == "" or not isclose(float(expected), actual, rel_tol=0, abs_tol=1e-12):
                raise ValueError(f"released recovery result differs for {row['case']}/{row['policy']}/{metric}")
        count += 1
    if count != len(published):
        raise ValueError("factorial rows do not cover the full released cohort")
    return count


def _scenario_replay(case):
    key = f"{case.seed}/{case.id}"
    slots, barrier = matched_inspections(len(case.plan.events), INSPECTIONS, RECOVERY_LATENCY, key)
    quantities = execute(case)
    outcomes, journals, rows = {}, {}, []
    for name, policy in FACTORIAL_POLICIES.items():
        journal = []
        outcome = recover(case.plan, quantities, slots, policy, key, latency=RECOVERY_LATENCY,
                          intervene_at=barrier, journal=journal)
        if outcome.inspections != INSPECTIONS:
            raise RuntimeError(f"unequal realized cost for {case.id}/{name}")
        outcomes[name], journals[name] = outcome, journal
        rows.append({"case": case.id, "family": case.family, "seed": case.seed, "policy": name,
                     "decision_clock": barrier} | asdict(policy) | recovery_metrics(case, outcome))
    evidence = None
    local, targeted = rows[0], rows[-1]
    if targeted["remaining_invalid_artifacts"] > local["remaining_invalid_artifacts"]:
        evidence = {
            "case": case.id, "family": case.family, "seed": case.seed, "faults": case.faults,
            "inspection_slots": slots, "decision_clock": barrier, "deliverables": sorted(case.plan.deliverables),
            "events": [asdict(event) | {"quantity": quantities[event.step], "origins": sorted(case.origins[event.step])}
                       for event in case.plan.events],
            "runs": {
                name: {"metrics": row, "active_steps": sorted(outcomes[name].active_steps),
                       "invalid_active": sorted(step for step in outcomes[name].active_steps if case.origins[step]),
                       "withdrawn": sorted(outcomes[name].withdrawn), "skipped": sorted(outcomes[name].skipped),
                       "journal": [asdict(record) | {"type": "inspection" if isinstance(record, InspectionRecord)
                                                    else "publication"} for record in journals[name]]}
                for name, row in zip(FACTORIAL_POLICIES, rows, strict=True)
            },
        }
    return rows, evidence


def _summaries(rows, replicates):
    cells = defaultdict(list)
    for row in rows:
        cells[row["case"]].append(row)
    effects = defaultdict(lambda: defaultdict(list))
    policy_values = defaultdict(list)
    directions = defaultdict(Counter)
    for four in cells.values():
        family = four[0]["family"]
        for metric in RECOVERY_OUTCOMES:
            values = [row[metric] for row in four]
            if any(value is None for value in values):
                continue
            for name, effect in paired_effects(*values).items():
                effects["all", metric, name][family].append(effect)
                effects[family, metric, name][family].append(effect)
            for row, value in zip(four, values, strict=True):
                policy_values["all", row["policy"], metric].append(value)
                policy_values[family, row["policy"], metric].append(value)
            difference = values[-1] - values[0]
            for scope in ("all", family):
                directions[scope, metric]["increase" if difference > 0 else "decrease" if difference < 0 else "tie"] += 1
    return (
        [{"family": family, "metric": metric, "contrast": contrast} | bootstrap_interval(strata, replicates)
         for (family, metric, contrast), strata in effects.items()],
        [{"family": family, "policy": policy, "metric": metric, "n": len(values), "estimate": mean(values)}
         for (family, policy, metric), values in policy_values.items()],
        [{"family": family, "metric": metric, "decrease": counts["decrease"], "tie": counts["tie"],
          "increase": counts["increase"]} for (family, metric), counts in directions.items()],
    )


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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap", type=int, default=10_000)
    args = parser.parse_args()
    if args.output.exists() or args.bootstrap < 1:
        parser.error("use a new output directory and positive bootstrap count")
    started = perf_counter()
    rows, degradations = [], []
    for case in generate_scenarios(seeds=tuple(SEEDS)):
        four, degradation = _scenario_replay(case)
        rows.extend(four)
        if degradation:
            degradations.append(degradation)
    parity = _published_parity(rows)
    effects, means, directions = _summaries(rows, args.bootstrap)
    with publish_directory(args.output) as stage:
        write_csv(stage / "scenarios.csv", rows)
        write_csv(stage / "effects.csv", effects)
        write_csv(stage / "policy_means.csv", means)
        write_csv(stage / "directions.csv", directions)
        traces = stage / "degradation-cases"
        traces.mkdir()
        for case in degradations:
            _write_case(traces, case)
        write_json(stage / "metadata.json", {"classification": "post_hoc_exploratory", "source_commit": "10f9707d5fc94712708c1d318402e35719d47556",
                   "seeds": SEEDS, "scenarios": len(rows) // len(FACTORIAL_POLICIES), "rows": len(rows),
                   "inspections": INSPECTIONS, "validation_latency": RECOVERY_LATENCY, "validator": "perfect",
                   "bootstrap_replicates": args.bootstrap, "published_rows_verified": parity, "residual_degradations": len(degradations),
                   "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Wrote {len(rows)} factorial outcomes and {len(degradations)} complete degradation traces to {args.output}")


if __name__ == "__main__":
    main()

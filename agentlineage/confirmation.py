import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

from .artifacts import write_json
from .benchmark import bootstrap_interval


SEEDS = [503, 547, 593, 641, 691]
REPLICATES = 10_000


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def complete_pairs(rows: list[dict], scenario_key: str, left: str, right: str, count: int) -> bool:
    keys = [(row[scenario_key], row["policy"]) for row in rows if row["policy"] in (left, right)]
    expected_cases = {case for case, _ in keys}
    expected = {(case, policy) for case in expected_cases for policy in (left, right)}
    return len(expected_cases) == count and len(keys) == len(expected) and set(keys) == expected


def _paired(rows, scenario_key, left, right, metric):
    pairs = {(row[scenario_key], row["policy"]): row for row in rows}
    strata = defaultdict(list)
    for (case, policy), candidate in pairs.items():
        if policy != left:
            continue
        baseline = pairs[case, right]
        if candidate[metric] and baseline[metric]:
            strata[candidate["family"]].append(float(candidate[metric]) - float(baseline[metric]))
    return strata


def _evaluate(strata, direction: str, threshold: float) -> dict:
    ordinary = bootstrap_interval(strata, REPLICATES)
    adjusted = bootstrap_interval(strata, REPLICATES, .05 / 3)
    bound = adjusted["ci_low"] if direction == "above" else adjusted["ci_high"]
    passes = bound is not None and (bound > threshold if direction == "above" else bound < threshold)
    return ordinary | {"adjusted_one_sided_bound": bound, "direction": direction, "threshold": threshold, "passes": passes}


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the reserved-seed protocol without retuning its comparisons.")
    parser.add_argument("--attribution", required=True, type=Path)
    parser.add_argument("--recovery", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="write the decisions to a fresh JSON file")
    args = parser.parse_args()
    if args.output and args.output.exists():
        parser.error("use a new confirmation output file")
    attribution = json.loads((args.attribution / "metadata.json").read_text(encoding="utf-8"))
    recovery = json.loads((args.recovery / "metadata.json").read_text(encoding="utf-8"))
    if (attribution["seeds"] != SEEDS or recovery["equal_cost_seeds"] != SEEDS or attribution["per_family"] != 50
            or attribution["validation"] != {"false_positive": 0, "false_negative": 0}
            or not attribution.get("attribution_only") or not recovery.get("matched_recovery_only")):
        parser.error("expected restricted runs with reserved seeds, the ideal validator and 50 attribution cases per family")

    alerts = [row for row in _read_csv(args.attribution / "scenario_metrics.csv")
              if row["experiment"] == "A" and row["budget_pct"] == "20"]
    matched = [row for row in _read_csv(args.recovery / "equal_cost.csv")
               if row["mode"] == "matched" and row["planned_inspections"] == "8"]
    if not complete_pairs(alerts, "scenario_id", "chronological", "validated", 250):
        parser.error("expected one chronological and one validated attribution record per case")
    if not complete_pairs(matched, "case", "targeted", "local", 250) or any(row["inspections"] != "8" for row in matched):
        parser.error("expected one targeted and one local recovery record with eight actual inspections per case")
    tests = (
        ("attribution_given_unobserved_origin", _paired(alerts, "scenario_id", "chronological", "validated",
                                                        "attribution_given_unobserved_origin"), "above", 0),
        ("task_completion_rate", _paired(matched, "case", "targeted", "local", "task_completion_rate"), "above", 0),
        ("remaining_invalid_artifacts", _paired(matched, "case", "targeted", "local", "remaining_invalid_artifacts"),
         "below", .10),
    )
    decisions = {metric: _evaluate(strata, direction, threshold) for metric, strata, direction, threshold in tests}
    if args.output:
        write_json(args.output, decisions)
    print(json.dumps(decisions, indent=2))


if __name__ == "__main__":
    main()

"""Run the frozen prospective factorial replication from its published source commit."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
from platform import python_version
from statistics import mean
import subprocess
from time import perf_counter

from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.benchmark import RECOVERY_LATENCY, RECOVERY_OUTCOMES, recovery_metrics
from agentlineage.cluster_intervals import PairedCase, clustered_interval
from agentlineage.interventions import FACTORIAL_POLICIES
from agentlineage.recovery import matched_inspections, recover
from agentlineage.scenarios import Family, execute, generate_scenarios
from experiments.factorial_recovery import paired_effects


BRANCH = "research/factorial-preregistration"
REPOSITORY = "thekester/agentlineage"
SEEDS = tuple(range(42001, 42031))
CASES_PER_SEED_FAMILY = 10
INSPECTIONS = 8
REPLICATES = 20_000
TAIL = .05 / 2
PRIMARY = (
    ("continuation_completion", "task_completion_rate", "continue_agent_main", "above", .02),
    ("descendants_residual", "remaining_invalid_artifacts", "withdraw_with_agent_continuing", "below", -.10),
)


def _receipt(path: Path) -> dict:
    receipt = json.loads(path.read_text(encoding="utf-8"))
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], text=True)
    if dirty or receipt.get("repository") != REPOSITORY or receipt.get("branch") != BRANCH or receipt.get("commit") != commit:
        raise ValueError("use the clean published protocol commit identified in the receipt")
    observed = datetime.fromisoformat(receipt["remote_observed_at_utc"])
    if observed.tzinfo is None or observed > datetime.now(timezone.utc):
        raise ValueError("invalid publication observation time")
    return receipt


def generate_pair_rows():
    count = len(SEEDS) * CASES_PER_SEED_FAMILY
    cohort = generate_scenarios(per_family=count, seeds=SEEDS)
    actual = Counter((case.seed, case.family) for case in cohort)
    if actual != {(seed, family): CASES_PER_SEED_FAMILY for seed in SEEDS for family in Family}:
        raise RuntimeError("the generated factorial cohort departed from its frozen design")
    rows = []
    contrasts = defaultdict(list)
    for case in cohort:
        quantities = execute(case)
        key = f"{case.seed}/{case.id}"
        slots, barrier = matched_inspections(len(case.plan.events), INSPECTIONS, RECOVERY_LATENCY, key)
        cells = {}
        for name, policy in FACTORIAL_POLICIES.items():
            outcome = recover(case.plan, quantities, slots, policy, key, latency=RECOVERY_LATENCY, intervene_at=barrier)
            if outcome.inspections != INSPECTIONS:
                raise RuntimeError(f"the fixed inspection count failed for {case.id}/{name}")
            cells[name] = recovery_metrics(case, outcome)
            rows.append({"case": case.id, "seed": case.seed, "family": case.family, "policy": name}
                        | cells[name])
        for metric in RECOVERY_OUTCOMES:
            values = [cells[name][metric] for name in ("local", "local_with_descendants", "withdraw_only", "targeted")]
            if any(value is None for value in values):
                continue
            for name, effect in paired_effects(*values).items():
                contrasts[metric, name].append(PairedCase(case.seed, case.family, effect))
    return rows, contrasts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a new artifact directory")
    try:
        receipt = _receipt(args.receipt)
    except (ValueError, KeyError) as error:
        parser.error(str(error))
    started_at = datetime.now(timezone.utc).isoformat()
    started = perf_counter()
    rows, contrasts = generate_pair_rows()
    decisions, seed_means = [], []
    for name, metric, contrast, direction, threshold in PRIMARY:
        cases = tuple(contrasts[metric, contrast])
        if len(cases) != len(SEEDS) * CASES_PER_SEED_FAMILY * len(Family):
            raise RuntimeError("a primary endpoint is missing matched outcomes")
        bounds = clustered_interval(cases, "seed", REPLICATES, TAIL)
        bound = bounds["ci_low"] if direction == "above" else bounds["ci_high"]
        passes = bound > threshold if direction == "above" else bound < threshold
        decisions.append({"endpoint": name, "metric": metric, "contrast": contrast, "direction": direction,
                          "threshold": threshold, "adjusted_bound": bound, "passes": passes} | bounds)
        for seed in SEEDS:
            seed_means.append({"endpoint": name, "seed": seed, "paired_mean": mean(case.value for case in cases if case.seed == seed)})
    secondary = [{"metric": metric, "contrast": contrast, "estimate": mean(case.value for case in cases), "n": len(cases)}
                 for (metric, contrast), cases in contrasts.items()]
    with publish_directory(args.output) as stage:
        write_csv(stage / "scenario_outcomes.csv", rows)
        write_csv(stage / "primary_seed_means.csv", seed_means)
        write_csv(stage / "descriptive_contrasts.csv", secondary)
        write_json(stage / "decisions.json", decisions)
        write_json(stage / "publication_receipt.json", receipt)
        write_json(stage / "metadata.json", {"protocol_commit": receipt["commit"], "started_at_utc": started_at,
                   "seeds": SEEDS, "cases_per_seed_family": CASES_PER_SEED_FAMILY, "excluded_cases": 0,
                   "inspections": INSPECTIONS, "bootstrap_replicates": REPLICATES, "one_sided_tail": TAIL,
                   "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Wrote {len(rows)} policy outcomes and {len(decisions)} prospective decisions")


if __name__ == "__main__":
    main()

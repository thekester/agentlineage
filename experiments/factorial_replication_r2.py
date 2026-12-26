"""Run the reserved noisy-validator factorial experiment after an explicit freeze."""

import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from platform import python_version
import subprocess
from time import perf_counter

from agentlineage.artifacts import publish_directory, write_json
from agentlineage.benchmark import RECOVERY_LATENCY
from agentlineage.monitoring import Validation
from agentlineage.scenarios import Family, generate_scenarios
from experiments.factorial_recovery import INSPECTIONS, REPOSITORY, _summaries, replay_cases, write_replay


PROTOCOL = "docs/preregistration-factorial-r2.md"
RUNNER = "experiments/factorial_replication_r2.py"
SEEDS = tuple(range(43101, 43131))
CASES_PER_SEED_FAMILY = 10
REPLICATES = 20_000
VALIDATOR = Validation(false_positive=.02, false_negative=.10)
PRIMARY = (
    ("task_completion_rate", "continue_agent_main", "above", .02),
    ("remaining_invalid_artifacts", "withdraw_with_agent_continuing", "below", -.10),
)


def _git(*args):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), *args], text=True, stderr=subprocess.PIPE).strip()


def _verify_freeze(approved_commit):
    head = _git("rev-parse", "HEAD")
    if approved_commit != head:
        raise ValueError("check out the exact user-approved protocol commit")
    _git("ls-files", "--error-unmatch", "--", PROTOCOL, RUNNER)
    if _git("status", "--porcelain", "--untracked-files=all", "--", PROTOCOL, "agentlineage", "experiments"):
        raise ValueError("the protocol and executable source must match the approved commit")
    return head


def _decisions(effects):
    estimates = {(row["metric"], row["contrast"]): row for row in effects if row["family"] == "all"}
    total_cases = len(SEEDS) * CASES_PER_SEED_FAMILY * len(Family)
    decisions = []
    for metric, contrast, direction, threshold in PRIMARY:
        effect = estimates.get((metric, contrast))
        if effect is None or effect["n"] != total_cases or effect["clusters"] != len(SEEDS):
            raise ValueError(f"missing reserved paired observations for {metric}/{contrast}")
        # Two one-sided tests at .05/2 use the endpoints of the ordinary two-sided 95% interval.
        bound = effect["ci_low"] if direction == "above" else effect["ci_high"]
        decisions.append({"metric": metric, "contrast": contrast, "direction": direction, "threshold": threshold,
                          "estimate": effect["estimate"], "ci_low": effect["ci_low"], "ci_high": effect["ci_high"],
                          "n": effect["n"], "seed_blocks": effect["clusters"], "adjusted_tail": .025,
                          "adjusted_one_sided_bound": bound,
                          "passes": bound > threshold if direction == "above" else bound < threshold})
    return decisions


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-commit", required=True, help="full commit hash approved by the study owner")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a new artifact directory")
    try:
        commit = _verify_freeze(args.freeze_commit)
    except (ValueError, subprocess.CalledProcessError) as error:
        parser.error(f"reserved cohort is locked until the protocol is explicitly frozen ({error})")

    started_at = datetime.now(timezone.utc).isoformat()
    started = perf_counter()
    cohort = generate_scenarios(per_family=len(SEEDS) * CASES_PER_SEED_FAMILY, seeds=SEEDS)
    design = {(seed, family): CASES_PER_SEED_FAMILY for seed in SEEDS for family in Family}
    if Counter((case.seed, case.family) for case in cohort) != design or len({case.id for case in cohort}) != len(cohort):
        raise RuntimeError("generated cohort does not match the reserved design")
    rows, degradations = replay_cases(cohort, VALIDATOR)
    effects, means, directions = _summaries(rows, REPLICATES)
    decisions = _decisions(effects)
    with publish_directory(args.output) as stage:
        write_replay(stage, rows, degradations, effects, means, directions)
        write_json(stage / "decisions.json", decisions)
        write_json(stage / "metadata.json", {"classification": "prospective_noisy_validator_replication",
                   "protocol_commit": commit, "started_at_utc": started_at,
                   "seeds": SEEDS, "scenarios": len(cohort), "rows": len(rows), "excluded_cases": 0,
                   "cases_per_seed_family": CASES_PER_SEED_FAMILY, "inspections": INSPECTIONS,
                   "validator": asdict(VALIDATOR), "validation_latency": RECOVERY_LATENCY,
                   "bootstrap_replicates": REPLICATES, "bootstrap_unit": "seed", "degradation_cases": len(degradations),
                   "python": python_version(), "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Wrote {len(rows)} factorial outcomes and {len(decisions)} reserved decisions")


if __name__ == "__main__":
    main()

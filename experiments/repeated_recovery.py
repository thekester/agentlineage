"""Estimate all-trial completion and clean completion using verified recovery journals."""
import argparse
from collections import defaultdict
from math import comb
from pathlib import Path
from statistics import mean

from agentlineage.artifacts import publish_directory, write_csv, write_json
from experiments.model_recovery_audit import verify


def summarize(rows, n):
    keys = ("environment", "model", "mode", "policy")
    tasks = defaultdict(dict)
    for row in rows:
        key = tuple(row[k] for k in (*keys, "task", "secondary"))
        if row["trial"] in tasks[key]:
            raise ValueError("Duplicate trial")
        complete = row["task_completion_rate"] == 1
        clean = complete and row["remaining_invalid_artifacts"] == 0
        if clean != row["joint_safe_completion"]:
            raise ValueError("Inconsistent safe completion")
        tasks[key][row["trial"]] = (complete, clean)
    scores, groups = [], defaultdict(list)
    for key, trials in sorted(tasks.items()):
        if set(trials) != set(range(1, n + 1)):
            raise ValueError("Missing or unexpected trial")
        for index, endpoint in enumerate(("full_completion", "joint_safe_completion")):
            s = sum(t[index] for t in trials.values())
            for k in range(1, n + 1):
                rate = comb(s, k) / comb(n, k)
                scores.append(dict(zip((*keys, "task", "secondary"), key, strict=True)) |
                              dict(endpoint=endpoint, trials=n, successes=s, k=k, all_k=rate))
                groups[(*key[:4], endpoint, k)].append(rate)
    means = [dict(zip((*keys, "endpoint", "k"), key, strict=True)) |
             dict(task_pairs=len(values), mean_all_k=mean(values)) for key, values in groups.items()]
    return scores, means


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh output directory")
    _, rows = verify(args.source)
    n = max(r["trial"] for r in rows)
    scores, means = summarize(rows, n)
    with publish_directory(args.output) as out:
        write_csv(out / "tasks.csv", scores)
        write_csv(out / "summary.csv", means)
        write_json(out / "metadata.json", {"status": "exploratory", "source": args.source.as_posix(),
                                           "outcomes": len(rows), "trials": n})

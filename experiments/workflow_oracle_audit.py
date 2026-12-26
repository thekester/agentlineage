"""Recompute archived workflow labels and scores with the separate reference evaluator."""

import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from platform import python_version
from time import perf_counter

from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.workflow_tasks import CSV, SOFTWARE, build_tasks


REPOSITORY = Path(__file__).resolve().parents[1]
ARCHIVES = ("workflow-pilot", "literature-workflow-smoke", "workflow-reliability-pilot")
ENVIRONMENTS = {environment.name: environment for environment in (SOFTWARE, CSV)}


def _read_archive(directory):
    tasks_path, decisions_path = (directory / name for name in ("tasks.jsonl", "decisions.jsonl"))
    contents = [path.read_bytes() for path in (tasks_path, decisions_path)]
    tasks, decisions = [[json.loads(line) for line in raw.splitlines()] for raw in contents]
    checksums = {path.name: sha256(raw).hexdigest() for path, raw in zip((tasks_path, decisions_path), contents, strict=True)}
    return tasks, decisions, checksums


def audit_archive(archive, tasks, decisions):
    task_index, task_review, decision_review = {}, [], []
    counts = Counter(row["environment"] for row in tasks)
    regenerated = {(name, task.id): json.loads(json.dumps(asdict(task)))
                   for name, count in counts.items() for task in build_tasks(ENVIRONMENTS[name], count)}
    for row in tasks:
        identity = row["environment"], row["id"]
        if identity in task_index:
            raise ValueError(f"duplicate archived task in {archive}: {identity}")
        oracle = ENVIRONMENTS[identity[0]].reference
        initial = tuple(map(tuple, row["inputs"])) if identity[0] == "csv" else tuple(row["inputs"])
        first, second = row["steps"]
        intermediate = oracle(first, initial)
        expected = oracle(second, intermediate)
        intermediate, expected = json.loads(json.dumps((intermediate, expected)))
        task_review.append({"archive": archive, "environment": identity[0], "task": identity[1],
                            "intermediate_matches": intermediate == row["intermediate"],
                            "expected_matches": expected == row["expected"],
                            "regenerated_fixture_matches": regenerated.get(identity) == {
                                key: row[key] for key in ("id", "steps", "inputs", "intermediate", "expected")}})
        task_index[identity] = intermediate, expected

    seen = set()
    for row in decisions:
        identity = row["environment"], row["task"]
        run = row["model"], *identity, row.get("trial")
        if run in seen:
            raise ValueError(f"duplicate archived workflow outcome in {archive}: {run}")
        seen.add(run)
        intermediate, expected = task_index[identity]
        first_pass = row["first_output"] == intermediate
        workflow_pass = row["final_output"] == expected
        decision_review.append({"archive": archive, "model": run[0], "environment": identity[0], "task": identity[1],
                                "trial": row.get("trial"), "recomputed_stage_one_pass": first_pass,
                                "recomputed_workflow_pass": workflow_pass,
                                "stage_one_score_matches": first_pass == row["stage_one_pass"],
                                "workflow_score_matches": workflow_pass == row["workflow_pass"]})
    return task_review, decision_review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a new audit output directory")
    started = perf_counter()
    tasks, decisions, checksums = [], [], {}
    for archive in ARCHIVES:
        frozen_tasks, observed_decisions, checksums[archive] = _read_archive(REPOSITORY / "results" / archive)
        task_rows, decision_rows = audit_archive(archive, frozen_tasks, observed_decisions)
        tasks.extend(task_rows)
        decisions.extend(decision_rows)
    with publish_directory(args.output) as stage:
        write_csv(stage / "task_checks.csv", tasks)
        write_csv(stage / "decision_checks.csv", decisions)
        write_json(stage / "metadata.json", {"classification": "retrospective_artifact_check", "input_sha256": checksums,
                   "task_records": len(tasks), "decision_records": len(decisions), "python": python_version(),
                   "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Recomputed {len(tasks)} archived task records and {len(decisions)} recorded decisions")


if __name__ == "__main__":
    main()

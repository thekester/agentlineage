"""Recompute archived workflow interventions and compare modes on matched trials."""

import argparse
from collections import defaultdict
import csv
from dataclasses import asdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import mean

from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.interventions import FACTORIAL_POLICIES
from agentlineage.model import StructuredAction
from experiments.model_recovery import MODELS, run, schedule, summarize


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def check_csv(path, expected):
    with path.open(encoding="utf-8", newline="") as stream:
        actual = list(csv.DictReader(stream))
    if actual != [{k: "" if v is None else str(v) for k, v in row.items()} for row in expected]:
        raise ValueError(f"{path.name} disagrees with journal replay")


def verify(source):
    metadata = json.loads((source / "metadata.json").read_text(encoding="utf-8"))
    count, trials, subset = (metadata[k] for k in ("tasks_per_environment", "trials", "interactive_tasks_per_environment"))
    if not 0 <= subset <= count <= 50 or min(trials, count) < 1:
        raise ValueError("invalid design")
    if tuple(m["name"] for m in metadata["models"]) != MODELS:
        raise ValueError("unexpected models")
    panel = list(schedule(count, trials))
    expected = [key | {"steps": list(map(asdict, steps)), "seeds": seeds} for _, _, key, steps, seeds in panel]
    if read_jsonl(source / "schedule.jsonl") != json.loads(json.dumps(expected)):
        raise ValueError("recorded plan or sampling seeds changed")
    recorded = read_jsonl(source / "journals.jsonl")
    requests = [event for row in recorded for event in row["events"] if event["requested"]]
    if len(requests) != metadata["actual_model_requests"]:
        raise ValueError("incorrect request count")
    responses = iter(requests)

    def saved_chooser(env, model, seeds):
        def choose(number, author, target, inputs, available):
            event = next(responses, None)
            if (event is None or (event["action"] is not None) != (event["status"] == "accepted")
                    or event["status"] in ("author_stopped", "input_unavailable")):
                raise ValueError("missing or inconsistent response")
            return StructuredAction(event["action"], event["status"])
        return choose

    journals, outcomes = run(panel, MODELS, subset, saved_chooser)
    if next(responses, None) is not None or recorded != json.loads(json.dumps(journals)):
        raise ValueError("journal does not match replayed state, eligibility or response order")
    check_csv(source / "outcomes.csv", outcomes)
    check_csv(source / "summary.csv", summarize(outcomes))
    return journals, outcomes


def compare(journals, outcomes):
    groups = defaultdict(dict)
    for journal, score in zip(journals, outcomes, strict=True):
        if score["mode"] == "uninterrupted":
            continue
        key = score["environment"], score["model"], score["task"], score["trial"]
        groups[key][score["mode"], score["policy"]] = score, journal["events"]

    rows = []
    for (environment, model, task, trial), group in groups.items():
        identity = {"environment": environment, "model": model, "task": task, "trial": trial}
        contrasts = []
        for mode in ("offline", "interactive"):
            if (mode, "local") in group:
                contrasts.extend(((mode, a), (mode, b)) for a, b in combinations(FACTORIAL_POLICIES, 2))
        if ("interactive", "local") in group:
            contrasts.extend((("offline", p), ("interactive", p)) for p in FACTORIAL_POLICIES)
        for ref, treatment in contrasts:
            (a, before), (b, after) = group[ref], group[treatment]
            if (a["inspections"], a["alert"]) != (b["inspections"], b["alert"]):
                raise ValueError("interventions must share an inspection and alert")
            paired = [(x, y) for x, y in zip(before[2:], after[2:], strict=True)
                      if x["action"] is not None and y["action"] is not None]
            rows.append(identity | {"reference_mode": ref[0], "reference_policy": ref[1],
                        "mode": treatment[0], "policy": treatment[1], "inspections_each": a["inspections"],
                        "alert": a["alert"], "completion_delta": b["task_completion_rate"] - a["task_completion_rate"],
                        "invalid_delta": b["remaining_invalid_artifacts"] - a["remaining_invalid_artifacts"],
                        "paired_suffix_choices": len(paired),
                        "changed_choices": sum(x["action"] != y["action"] for x, y in paired)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a fresh directory")
    journals, outcomes = verify(args.source)
    rows = compare(journals, outcomes)
    groups = defaultdict(list)
    keys = ("environment", "model", "reference_mode", "reference_policy", "mode", "policy")
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    summary = [dict(zip(keys, key, strict=True)) | {"trials": len(pairs),
               "inspections_each_arm": sum(p["inspections_each"] for p in pairs),
               "completion_delta": mean(p["completion_delta"] for p in pairs),
               "invalid_delta": mean(p["invalid_delta"] for p in pairs),
               "paired_suffix_choices": sum(p["paired_suffix_choices"] for p in pairs),
               "changed_choices": sum(p["changed_choices"] for p in pairs)} for key, pairs in groups.items()]
    with publish_directory(args.output) as out:
        write_csv(out / "paired_trials.csv", rows)
        write_csv(out / "paired_summary.csv", summary)
        write_json(out / "metadata.json", {"classification": "exploratory", "source": args.source.as_posix(),
                   "journals_sha256": sha256((args.source / "journals.jsonl").read_bytes()).hexdigest(),
                   "verified_outcomes": len(outcomes), "new_model_requests": 0})


if __name__ == "__main__":
    main()

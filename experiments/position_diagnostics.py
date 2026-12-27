"""Audit isolated slot following and identical first-stage requests without inference."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from agentlineage.artifacts import write_csv, write_json, publish_directory
from agentlineage.workflow_tasks import CSV, build_tasks
from experiments.position_analysis import verified_panel
from experiments.position_bias import ARMS, CATALOG, design


CONTRASTS = {
    "prompt": ("AB", "CD", "AE", "FG"),
    "enum": ("AC", "BD", "AF", "EG"),
    "identifiers": ("GH",),
}


def classify(before, after, order):
    """Classify a selection on the new ordering, excluding stationary items."""
    if before["action"] is None or after["action"] is None:
        return "unpaired"
    if order is None:
        return "same" if before["action"] == after["action"] else "changed"
    old, new = order
    previous_slot = old.index(before["action"])
    if new[previous_slot] == before["action"]:
        return "stationary"
    if before["action"] == after["action"]:
        return "kept_action"
    if new[previous_slot] == after["action"]:
        return "kept_slot"
    return "neither"


def diagnostics(rows):
    # verified_panel has already checked the complete schedule and each response.
    index = {(r["model"], r["task"], r["stage"], r["mode"], r["arm"]): r for r in rows}
    tasks = build_tasks(CSV, len({r["task"] for r in rows}))
    schedule = design(tasks)
    comparisons, repeats, positions = [], [], []
    for model in sorted({r["model"] for r in rows}):
        for factor, pairs in CONTRASTS.items():
            for a, b in pairs:
                counts = Counter()
                for task in tasks:
                    for stage in (1, 2):
                        key = model, task.id, stage, "isolated"
                        before, after = index[*key, a], index[*key, b]
                        order = None
                        if factor != "identifiers":
                            order = tuple(getattr(schedule[task.id, stage, arm], factor + "_order")
                                          for arm in (a, b))
                        category = classify(before, after, order)
                        counts[category] += 1
                        if category != "unpaired" and before["action"] != after["action"]:
                            counts["changes"] += 1
                result = {"model": model, "factor": factor, "reference": a, "treatment": b,
                          "scheduled": 2 * len(tasks), "accepted_pairs": 2 * len(tasks) - counts["unpaired"],
                          "changed": counts["changes"]}
                if factor != "identifiers":
                    result.update({k: counts[k] for k in ("stationary", "kept_action", "kept_slot", "neither")})
                comparisons.append(result)
        for arm in ARMS:
            isolated = []
            paired = Counter()
            for task in tasks:
                first = index[model, task.id, 1, "isolated", arm]
                live = index[model, task.id, 1, "interactive", arm]
                if first["input"] != live["input"] or first["target"] != live["target"]:
                    raise ValueError("first-stage requests differ")
                paired[classify(first, live, None)] += 1
                isolated.extend((first, index[model, task.id, 2, "isolated", arm]))
            repeats.append({"model": model, "arm": arm, "scheduled": len(tasks),
                            "accepted_pairs": paired["same"] + paired["changed"], "changed": paired["changed"]})
            for channel in ("prompt", "enum"):
                for slot in range(1, len(CATALOG) + 1):
                    subset = [r for r in isolated if r[f"target_{channel}_position"] == slot]
                    correct = sum(r["action_match"] for r in subset)
                    positions.append({"model": model, "arm": arm, "order": channel, "target_position": slot,
                                      "scheduled": len(subset), "accepted": sum(r["action"] is not None for r in subset),
                                      "correct": correct, "accuracy": correct / len(subset) if subset else None})
    return comparisons, repeats, positions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a new directory")
    rows = verified_panel(args.panel)
    comparisons, repeats, positions = diagnostics(rows)
    with publish_directory(args.output) as out:
        write_csv(out / "isolated_contrasts.csv", comparisons)
        write_csv(out / "stage_one_repeats.csv", repeats)
        write_csv(out / "target_positions.csv", positions)
        write_json(out / "metadata.json", {"classification": "exploratory_retrospective",
                   "panel": args.panel.as_posix(), "new_model_requests": 0,
                   "decisions_sha256": sha256((args.panel / "decisions.jsonl").read_bytes()).hexdigest()})


if __name__ == "__main__":
    main()

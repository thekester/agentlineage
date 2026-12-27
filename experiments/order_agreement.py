"""Count errors retained when isolated decisions must agree under two presentations."""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from agentlineage.artifacts import publish_directory, write_csv, write_json
from experiments.position_analysis import verified_panel
from experiments.position_diagnostics import CONTRASTS


def compare(first, second):
    if any(first[k] != second[k] for k in ("input", "target", "model", "task", "stage")):
        raise ValueError("Mismatched isolated decisions")
    a, b = first["action"], second["action"]
    target = first["target"]
    if a is None or b is None:
        category = "missing"
    elif a != b:
        category = "disagree"
    else:
        category = "correct" if a == target else "wrong"
    return dict(task=first["task"], stage=first["stage"], first=a, second=b, target=target,
                outcome=category, first_correct=a == target, second_correct=b == target)


def summarize(pairs):
    n = len(pairs)
    counts = {key: sum(p["outcome"] == key for p in pairs)
              for key in ("correct", "wrong", "disagree", "missing")}
    kept = counts["correct"] + counts["wrong"]
    return dict(scheduled=n, kept=kept, **counts, coverage=kept / n,
                correct_per_scheduled=counts["correct"] / n,
                accuracy_if_kept=counts["correct"] / kept if kept else None,
                first_correct=sum(p["first_correct"] for p in pairs),
                second_correct=sum(p["second_correct"] for p in pairs))


def audit(rows):
    by_key = defaultdict(dict)
    for r in rows:
        if r["mode"] == "isolated":
            by_key[r["model"], r["task"], r["stage"]][r["arm"]] = r
    decisions, totals = [], []
    for model in sorted({key[0] for key in by_key}):
        for factor, contrasts in CONTRASTS.items():
            for a, b in contrasts:
                labels = dict(model=model, factor=factor, pair=a + b)
                pairs = [compare(group[a], group[b]) for key, group in by_key.items() if key[0] == model]
                decisions.extend(labels | p for p in pairs)
                totals.append(labels | summarize(pairs))
    return decisions, totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a fresh directory")
    decisions, totals = audit(verified_panel(args.panel))
    with publish_directory(args.output) as out:
        write_csv(out / "decisions.csv", decisions)
        write_csv(out / "summary.csv", totals)
        write_json(out / "metadata.json", dict(classification="exploratory_retrospective",
                   panel=args.panel.as_posix(), new_model_requests=0,
                   decisions_sha256=sha256((args.panel / "decisions.jsonl").read_bytes()).hexdigest()))


if __name__ == "__main__":
    main()

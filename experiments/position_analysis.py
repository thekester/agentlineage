"""Verify the CSV pilot or a new treatment panel and summarize paired choices."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from hashlib import sha256
from itertools import combinations
import json
from math import log2
from pathlib import Path
from statistics import mean

from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.model import StructuredAction
from agentlineage.workflow_tasks import CSV, build_tasks
from experiments.position_bias import ARMS, CATALOG, design, evaluate, first_displayed
from experiments.workflow_pilot import BRIEFS, MODELS


def records(path):
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def json_value(value):
    return json.loads(json.dumps(value))


def archived(source):
    tasks = build_tasks(CSV)
    expected = [asdict(task) | {"environment": "csv", "requests": [BRIEFS[t] for t in task.steps]}
                for task in tasks]
    catalog = json.loads((source / "metadata.json").read_text(encoding="utf-8"))["operation_catalogs"]["csv"]
    if (list(catalog.items()) != [(name, op.requirement) for name, op in CSV.operations.items()]
            or [r for r in records(source / "tasks.jsonl") if r["environment"] == "csv"] != json_value(expected)):
        raise ValueError("pilot catalog or tasks changed")
    schedule = design(tasks)
    decisions = [r for r in records(source / "decisions.jsonl") if r["environment"] == "csv"]
    by_key = {(r["model"], r["task"]): r for r in decisions}
    if len(decisions) != len(by_key) or set(by_key) != {(m, t.id) for m in MODELS for t in tasks}:
        raise ValueError("incomplete or duplicated CSV pilot")
    tasks_by_id = {t.id: t for t in tasks}
    for (model, task_id), row in by_key.items():
        task = tasks_by_id[task_id]
        actions = iter([row["first_action"], row["second_action"]])
        pair = evaluate(task, schedule, "A", "interactive", model,
                        lambda *_: StructuredAction(next(actions), "accepted"))
        if (row["format_errors"] or any(r["action"] is None for r in pair)
                or json_value([r["output"] for r in pair]) != [row["first_output"], row["final_output"]]
                or sum(r["action_match"] for r in pair) != row["correct_actions"]
                or [r["exact_state"] for r in pair] != [row["stage_one_pass"], row["workflow_pass"]]):
            raise ValueError(f"pilot mismatch for {task_id}/{model}")
        yield from pair
    for task in tasks:
        yield from evaluate(task, schedule, "A", "interactive", "first_displayed", first_displayed)


def verified_panel(source):
    metadata = json.loads((source / "metadata.json").read_text(encoding="utf-8"))
    tasks = build_tasks(CSV, metadata["tasks"])
    schedule = design(tasks)
    expected = [{"task": t, "stage": s, "arm": a} | asdict(v) for (t, s, a), v in schedule.items()]
    if (records(source / "schedule.jsonl") != json_value(expected)
            or records(source / "tasks.jsonl") != json_value(list(map(asdict, tasks)))):
        raise ValueError("changed schedule or task")
    rows = records(source / "decisions.jsonl")
    models = ["first_displayed"] + [m["name"] for m in metadata["models"]]
    if tuple(models[1:]) not in ((), MODELS):
        raise ValueError("unexpected models")
    if len(rows) != len(tasks) * len(models) * 4 * len(ARMS):
        raise ValueError("unexpected panel size")
    if sum(r["model_requests"] for r in rows) != metadata["model_requests"]:
        raise ValueError("model request count mismatch")
    offset = 0
    for mode in ("isolated", "interactive"):
        for model in models:
            for task in tasks:
                for arm in ARMS:
                    pair = rows[offset:offset+2]
                    offset += 2
                    responses = iter(StructuredAction(r["response"], r["status"]) for r in pair)
                    choose = first_displayed if model == "first_displayed" else lambda *_: next(responses)
                    if (any((r["status"] == "accepted") != (r["action"] is not None)
                            or (r["response"] is None) != (r["action"] is None) for r in pair)
                            or pair != json_value(evaluate(task, schedule, arm, mode, model, choose))):
                        raise ValueError(f"panel mismatch for {mode}/{model}/{task.id}/{arm}")
    return rows


def metrics(rows):
    accepted = [r for r in rows if r["action"] is not None]
    counts = Counter(r["action"] for r in accepted)
    result = {"scheduled": len(rows), "accepted": len(accepted),
              "requests": sum(r["model_requests"] for r in rows),
              "action_accuracy": mean(r["action_match"] for r in rows),
              "state_accuracy": mean(r["exact_state"] for r in rows),
              "entropy_bits": -sum((n / len(accepted)) * log2(n / len(accepted))
                                   for n in counts.values()) if accepted else None}
    for channel in ("prompt", "enum"):
        slots = [r[channel + "_position"] for r in accepted]
        result[channel + "_first_rate"] = mean(i == 1 for i in slots) if slots else None
        result[channel + "_mean_position"] = mean(slots) if slots else None
    return result


def success(mode, rows):
    return {task: int(row["exact_state"] and (mode == "interactive" or rows[task, 1]["exact_state"]))
            for (task, stage), row in rows.items() if stage == 2}


def contrast(mode, base, treatment):
    if base.keys() != treatment.keys():
        raise ValueError("unmatched decisions")
    paired = [k for k in base if base[k]["action"] is not None and treatment[k]["action"] is not None]
    changes = [k for k in paired if base[k]["action"] != treatment[k]["action"]]
    complete = {t for t, s in paired if s == 1 and (t, 2) in paired}
    a, b = success(mode, base), success(mode, treatment)
    return {"scheduled": len(base), "accepted_pairs": len(paired), "changed": len(changes),
            "change_rate": len(changes) / len(paired) if paired else None,
            "complete_pairs": len(complete),
            "task_change_rate": len({t for t, s in changes} & complete) / len(complete) if complete else None,
            "action_accuracy_delta": mean(treatment[k]["action_match"] - base[k]["action_match"] for k in base),
            "success_delta": mean(b[k] - a[k] for k in a)}


def analyze(rows, out):
    groups = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        group = groups[row["model"], row["mode"]][row["arm"]]
        key = row["task"], row["stage"]
        if key in group:
            raise ValueError("duplicate task stage")
        group[key] = row
    scores, distributions, pairs = [], [], []
    for (model, mode), arms in groups.items():
        identity = {"model": model, "mode": mode}
        for arm, group in arms.items():
            outcomes = success(mode, group)
            for stage in (1, 2, "both"):
                subset = [r for (_, s), r in group.items() if stage in (s, "both")]
                key = identity | {"arm": arm, "stage": stage}
                score = key | metrics(subset)
                if stage == "both":
                    endpoint = "workflow_success" if mode == "interactive" else "isolated_joint_success"
                    score.update(tasks=len(outcomes), passes=sum(outcomes.values()))
                    score[endpoint] = mean(outcomes.values())
                scores.append(score)
                choices = Counter(r["action"] for r in subset)
                targets = Counter(r["target"] for r in subset)
                distributions.extend(key | {"action": action, "selected": choices[action], "requested": targets[action]}
                                     for action in CATALOG)
        for a, b in combinations(arms, 2):
            pairs.append(identity | {"reference": a, "treatment": b} | contrast(mode, arms[a], arms[b]))
    write_csv(out / "metrics.csv", scores)
    write_csv(out / "distributions.csv", distributions)
    if pairs:
        write_csv(out / "paired.csv", pairs)


def plot_isolated(rows, out):
    """Keep the original first operation distinct from the current first slot."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    labels = ("A   Original", "B   Reverse prompt", "C   Reverse enum", "D   Reverse both",
              "E   Shuffle prompt", "F   Shuffle enum", "G   Shuffle both", "H   G + opaque names")
    panel = [r for r in rows if r["mode"] == "isolated" and r["model"] in MODELS]
    if not panel:
        raise ValueError("plot requires a model panel")
    tasks = len({r["task"] for r in panel})
    cmap = LinearSegmentedColormap.from_list("choices", ["#eff5f5", "#75b6b5", "#07555c"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.6))
    fig.subplots_adjust(left=.225, right=.97, top=.72, bottom=.14, wspace=.12)
    fig.text(.04, .92, "Which CSV operation did the model choose?", weight="bold", fontsize=17)
    fig.text(.04, .855, f"Isolated reference inputs   /   {tasks} tasks   /   {tasks*2} scheduled decisions per arm and model",
             fontsize=11, color="#354757")
    for axis, model in zip(axes, MODELS, strict=True):
        values = []
        for arm in ARMS:
            subset = [r for r in panel if r["arm"] == arm and r["model"] == model]
            values.append([sum(r["prompt_position"] == 1 for r in subset),
                           sum(r["enum_position"] == 1 for r in subset),
                           sum(r["action"] == "normalize_code" for r in subset),
                           sum(r["action_match"] for r in subset)])
        axis.imshow(values, cmap=cmap, vmin=0, vmax=tasks * 2, aspect="auto")
        for i, line in enumerate(values):
            for j, count in enumerate(line):
                axis.text(j, i, str(count), ha="center", va="center", weight="bold",
                          color="white" if count > 1.25 * tasks else "#08323b")
        axis.set_title("Qwen2.5 " + model.split(":")[1].split("-")[0].upper(), fontsize=13, pad=10)
        axis.set_yticks(range(8), labels if axis is axes[0] else [""] * 8)
        axis.set_xticks(range(4), ["First in\nprompt", "First in\nenum", "Normalize\ncode", "Correct"])
        axis.tick_params(length=0, pad=7)
        axis.spines[:].set_visible(False)
    fig.text(.04, .018, "Counts can overlap. Opaque identifiers are decoded before scoring. All comparisons are exploratory.",
             color="#354757", fontsize=10)
    fig.savefig(out / "isolated.png", dpi=155)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, help="new run to verify, defaults to the historical CSV pilot")
    parser.add_argument("--plot", action="store_true", help="plot isolated choices from a model panel")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a fresh directory")
    source = args.panel or Path("results/workflow-pilot")
    rows = verified_panel(source) if args.panel else list(archived(source))
    with publish_directory(args.output) as out:
        analyze(rows, out)
        if args.plot:
            plot_isolated(rows, out)
        write_json(out / "metadata.json", {"classification": "exploratory_retrospective" if not args.panel else "exploratory",
                   "source": source.as_posix(), "decisions_sha256": sha256((source / "decisions.jsonl").read_bytes()).hexdigest()})


if __name__ == "__main__":
    main()

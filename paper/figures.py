"""Render the audit figures from the released experiment tables."""

import argparse
import csv
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MultipleLocator


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "paper" / "figures"
PALETTE = ("#586578", "#0b7d77", "#be5d2c")


def read(name):
    return read_csv(ROOT / "results" / name)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def save(figure, name, directory=OUTPUT):
    figure.savefig(directory / f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None})
    figure.savefig(directory / f"{name}.png", dpi=300)
    plt.close(figure)


def attribution(rows=None, directory=OUTPUT):
    rows = [row for row in (rows if rows is not None else read("al-01/attribution_alerts.csv"))
            if row["budget_pct"] == "20" and int(row["origin_count"])]
    policies = (("last_writer", "Last writer"), ("chronological", "Chronological"), ("validated", "Validated"))
    groups = (("first_alert", "True", "First alert"), ("first_alert", "False", "Later alerts"),
              ("origin_observed_by_alert", "True", "Origin flagged"),
              ("origin_observed_by_alert", "False", "Origin unflagged"))
    figure, axis = plt.subplots(figsize=(7.1, 2.95), layout="constrained")
    samples = [sum(row["policy"] == "validated" and row[field] == criteria for row in rows)
               for field, criteria, title in groups]
    for index, (policy, label) in enumerate(policies):
        values = []
        for field, criteria, title in groups:
            selected = [row for row in rows if row["policy"] == policy and row[field] == criteria]
            values.append(sum(row["correct"] == "True" for row in selected) / len(selected))
        axis.bar([group + (index - 1) * .23 for group in range(len(groups))], values, .22,
                 color=PALETTE[index], label=label, zorder=3)
    axis.set_xticks(range(len(groups)), [f"{group[2]}\n$n={n}$" for group, n in zip(groups, samples, strict=True)])
    axis.set(ylabel="Exact origin accuracy", ylim=(0, 1.05))
    axis.yaxis.set_major_locator(MultipleLocator(.25))
    axis.yaxis.set_major_formatter(PercentFormatter(1))
    axis.grid(axis="y", alpha=.22)
    axis.legend(loc="lower left", bbox_to_anchor=(0, 1), ncols=3, frameon=False, borderaxespad=0)
    save(figure, "attribution", directory)


def recovery():
    rows = [row for row in read("al-04-06/equal_cost_differences.csv") if row["mode"] == "matched"]
    figure, axes = plt.subplots(ncols=2, figsize=(7.1, 2.65), layout="constrained")
    specs = (("task_completion_rate", "Completion gain (pp)", 100),
             ("remaining_invalid_artifacts", "Invalid artifacts per case", 1))
    for axis, (metric, label, factor), color in zip(axes, specs, PALETTE[1:], strict=True):
        selected = sorted((row for row in rows if row["metric"] == metric), key=lambda row: int(row["planned_inspections"]))
        scores = [float(row["estimate"]) * factor for row in selected]
        low = [score - factor * float(row["ci_low"]) for score, row in zip(scores, selected, strict=True)]
        high = [factor * float(row["ci_high"]) - score for score, row in zip(scores, selected, strict=True)]
        sizes = [int(row["planned_inspections"]) for row in selected]
        axis.axhline(0, color="#52606b", linewidth=.8, linestyle="--")
        axis.errorbar(sizes, scores, yerr=(low, high), color=color, marker="o", linewidth=1.5, capsize=4)
        axis.set(xlabel="Actual inspections per scenario", ylabel=label, xticks=sizes)
        axis.grid(axis="y", alpha=.22)
    save(figure, "recovery")


def source_probe(root, directory):
    metrics = {row["prompt"]: float(row["balanced_accuracy"]) for row in read_csv(root / "source-probe" / "metrics.csv")
               if row["dimension"] == "all" and row["model"] == "smollm2:135m"}
    choices = read_csv(root / "source-probe" / "confusion.csv")
    variants = (("original", "Original"), ("linebreaks", "Line breaks"), ("numbered", "Numbered"),
                ("rules_reversed", "Reversed rules"), ("schema_reversed", "Reversed enum"), ("neutral", "Neutral labels"))
    recall = []
    for key, _ in variants:
        source = [row for row in choices if row["prompt"] == key and row["expected"] == "source"]
        recall.append(sum(int(row["count"]) for row in source if row["chosen"] == "source") /
                      sum(int(row["count"]) for row in source))
    figure, axis = plt.subplots(figsize=(7.2, 3.2), layout="constrained")
    positions = range(len(variants))
    axis.bar([p - .19 for p in positions], [metrics[name] for name, _ in variants], .36, label="Balanced accuracy",
             color=PALETTE[0], zorder=3)
    axis.bar([p + .19 for p in positions], recall, .36, label="Recall on empty inputs", color=PALETTE[1], zorder=3)
    axis.set_xticks(list(positions), [label.replace(" ", "\n") for _, label in variants])
    axis.set(ylabel="Share of cases", ylim=(0, 1.05))
    axis.yaxis.set_major_formatter(PercentFormatter(1))
    axis.grid(axis="y", alpha=.22)
    axis.legend(loc="lower left", bbox_to_anchor=(0, 1), frameon=False, ncols=2, borderaxespad=0)
    save(figure, "smollm2_source_probe", directory)


def topology(root, directory):
    rows = [row for row in read_csv(root / "sensitivity" / "information.csv") if row["budget_pct"] == "20"]
    names = ("chain", "star", "tree", "diamond", "random_dag", "modular_dag")
    labels = ("Chain", "Star", "Tree", "Diamond", "Random\nDAG", "Modular\nDAG")
    policies = (("graph", "Offline fan-out"), ("online", "Prefix only"), ("periodic", "Periodic"))
    figure, axes = plt.subplots(ncols=2, sharey=True, figsize=(7.6, 3.4), layout="constrained")
    for axis, place, title in zip(axes, ("uniform", "conditioned"), ("Uniform faults", "Conditioned faults"), strict=True):
        axis.set_title(title, fontsize=11, loc="left")
        for index, (policy, label) in enumerate(policies):
            values = [mean(float(row["recall"]) for row in rows if row["topology"] == shape
                           and row["policy"] == policy and row["placement"] == place) for shape in names]
            axis.bar([i + (index - 1) * .23 for i in range(len(names))], values, .22, color=PALETTE[index], label=label, zorder=3)
        axis.set_xticks(range(len(names)), labels, fontsize=8)
        axis.yaxis.set_major_formatter(PercentFormatter(1))
        axis.grid(axis="y", alpha=.22)
    axes[0].set_ylabel("Publication recall")
    handles, legend = axes[0].get_legend_handles_labels()
    figure.legend(handles, legend, loc="outside upper center", ncols=3, frameon=False)
    save(figure, "topology_at_matched_budget", directory)


def paired_recovery(root, directory):
    rows = [row for row in read_csv(root / "sensitivity" / "equal_cost_differences.csv") if row["mode"] == "matched"]
    specs = (("task_completion_rate", "Task completion (pp)", 100),
             ("remaining_invalid_artifacts", "Residual invalid artifacts", 1),
             ("valid_work_lost", "Valid publications lost", 1),
             ("recovery_success", "Complete recovery (pp)", 100))
    figure, axes = plt.subplots(nrows=2, ncols=2, figsize=(7.1, 4.65), layout="constrained")
    for axis, (metric, label, factor), color in zip(axes.flat, specs, (PALETTE[1], PALETTE[2]) * 2, strict=True):
        values = sorted((row for row in rows if row["metric"] == metric), key=lambda row: int(row["planned_inspections"]))
        budgets = [int(row["planned_inspections"]) for row in values]
        points = [factor * float(row["estimate"]) for row in values]
        errors = [[point - factor * float(row["ci_low"]) for point, row in zip(points, values, strict=True)],
                  [factor * float(row["ci_high"]) - point for point, row in zip(points, values, strict=True)]]
        axis.axhline(0, color="#52606b", linewidth=.8, linestyle="--")
        axis.errorbar(budgets, points, yerr=errors, color=color, marker="o", linewidth=1.5, capsize=4)
        axis.set(xticks=budgets, ylabel=label)
        axis.grid(axis="y", alpha=.22)
    figure.supxlabel("Actual inspections per scenario")
    save(figure, "targeted_minus_local", directory)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", type=Path, help="render revision artifacts without replacing the prior figures")
    args = parser.parse_args()
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": "white", "axes.labelcolor": "#18232f", "text.color": "#18232f", "pdf.fonttype": 42})
    if args.revision:
        directory = args.revision / "figures"
        directory.mkdir(exist_ok=False)
        attribution(read_csv(args.revision / "attribution" / "attribution_alerts.csv"), directory)
        source_probe(args.revision, directory)
        topology(args.revision, directory)
        paired_recovery(args.revision, directory)
    else:
        OUTPUT.mkdir(exist_ok=True)
        attribution()
        recovery()

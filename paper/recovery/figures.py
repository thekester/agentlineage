"""Render the paper's vector figures and check the archived decision summaries."""

import csv
import json
from pathlib import Path
from statistics import mean

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "results"
INK, BLUE, MUTED, GRID = "#20272d", "#00618b", "#58636b", "#d4d9dd"
mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": .55,
                     "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": MUTED,
                     "xtick.color": INK, "ytick.color": INK, "xtick.major.size": 2.5,
                     "ytick.major.size": 2.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5})


def save(fig, name):
    fig.savefig(HERE / (name + ".pdf"), metadata={"CreationDate": None, "Creator": "AgentLineage"})
    plt.close(fig)


def mechanism():
    fig = plt.figure(figsize=(5.65, 1.48))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 100), ylim=(0, 26))
    ax.axis("off")
    for x, label in [(25, "Before intervention"), (77, "After intervention")]:
        ax.text(x, 24, label, ha="center", weight="bold")
    ax.plot([51, 51], [0, 22], lw=.9, color=MUTED, ls=(0, (3, 3)))
    for x, y, label, accent in [(1, 13, "Bad entry\nby agent A", False),
                                (29, 13, "Copied total\nby agent B", True),
                                (66, 13, "Report using the total", False),
                                (66, 1, "New job for agent A", True)]:
        w = 20 if x < 60 else 32
        ax.add_patch(Rectangle((x, y), w, 8, lw=.9, ec=BLUE if accent else MUTED,
                               fc="#e9f4f9" if accent else "white"))
        ax.text(x+w/2, y+4, label, ha="center", va="center", color=BLUE if accent else INK, size=7.6)
    for start, end in [(21, 29), (49, 66)]:
        ax.add_patch(FancyArrowPatch((start, 17), (end, 17), arrowstyle="-|>", color=INK,
                                     mutation_scale=9, shrinkA=1, shrinkB=1))
    ax.text(11, 10.1, "Always withdrawn", ha="center", fontsize=7.2)
    ax.text(39, 10.1, "Withdraw copy?", color=BLUE, ha="center", fontsize=7.2)
    ax.text(58.5, 5, "Keep A\nactive?", ha="center", va="center", color=BLUE, fontsize=7.2)
    ax.text(1, 2, "Arrows show exact version reads.", color=MUTED, fontsize=7.2)
    save(fig, "mechanism")


def read_cohort(folder, file):
    source = RESULTS / folder
    with (source / file).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    cases = {}
    for row in rows:
        key = row["seed"], row["case"], row["family"]
        cell = cases.setdefault(key, {})
        if row["inspections"] != "8" or row["policy"] in cell:
            raise ValueError("unmatched costs or duplicate policy")
        cell[row["policy"]] = float(row["task_completion_rate"]), int(row["remaining_invalid_artifacts"])
    if len(cases) != 1500 or len({k[0] for k in cases}) != 30 or len(rows) != 6000:
        raise ValueError("incomplete cohort")
    changes = []
    for cells in cases.values():
        a, b, c, d = (cells[k] for k in ("local", "local_with_descendants", "withdraw_only", "targeted"))
        changes.append(((c[0]-a[0]+d[0]-b[0])/2, d[1]-c[1]))
    decisions = json.loads((source / "decisions.json").read_text(encoding="utf-8"))
    for j, decision in enumerate(decisions):
        if abs(mean(pair[j] for pair in changes) - decision["estimate"]) > 1e-10:
            raise ValueError("primary estimate mismatch")
    return cases, decisions


def effects(cohorts):
    fig, axes = plt.subplots(1, 2, figsize=(5.65, 1.62))
    fig.subplots_adjust(left=.117, right=.985, bottom=.28, top=.78, wspace=.23)
    for j, (ax, title, scale, limits, margin, unit) in enumerate(zip(
            axes, ("(a) Continue the author", "(b) Withdraw descendants"), (100, 1),
            ((0, 8), (-.8, 0)), (2, -.10), ("Completion change (pp)", "Change in invalid versions per case"))):
        ax.set(xlim=limits, ylim=(-.55, 1.65), xlabel=unit)
        ax.set_title(title, fontsize=8.5, weight="bold", loc="left")
        ax.set_yticks([1, 0], ["Perfect", "Noisy"] if j == 0 else ["", ""])
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x", lw=.4, color=GRID)
        ax.axvline(margin, color=MUTED, lw=.9, ls=(0, (3, 2)))
        for i, (_, decisions) in enumerate(cohorts):
            row = decisions[j]
            est, lo, hi = [row[k]*scale for k in ("estimate", "ci_low", "ci_high")]
            ax.errorbar(est, 1-i, xerr=[[est-lo], [hi-est]], fmt=("o", "s")[i],
                        color=(INK, BLUE)[i], markersize=4, capsize=2, lw=1.3)
            ax.text(est, 1-i+.23, f"{est:+.2f}" if not j else f"{est:+.3f}",
                    color=(INK, BLUE)[i], ha="center", size=7.4)
    save(fig, "effects")


def frontier(cohorts):
    fig, axes = plt.subplots(1, 2, figsize=(5.65, 2.18), sharey=True)
    fig.subplots_adjust(left=.124, right=.967, bottom=.24, top=.82, wspace=.12)
    for i, (ax, (cases, _)) in enumerate(zip(axes, cohorts)):
        ax.set(xlim=(.842, .944), ylim=(.48, .625), xlabel="Mean completion")
        ax.set_title(("(a) Perfect validation", "(b) Noisy validation")[i], fontsize=8.5,
                     loc="left", weight="bold")
        ax.set_xticks([.86, .88, .90, .92, .94])
        ax.set_yticks([.50, .55, .60])
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.grid(axis="y", lw=.45, color=GRID)
        for key, name, color, marker, offset in (
                ("local", "Local", INK, "o", (5, -12)),
                ("local_with_descendants", "Local + D", INK, "s", (4, 6)),
                ("withdraw_only", "Withdraw only", BLUE, "o", (-5, -12)),
                ("targeted", "Targeted", BLUE, "s", (-5, 6))):
            points = [case[key] for case in cases.values()]
            x, y = mean(c for c, _ in points), mean(r > 0 for _, r in points)
            ax.plot(x, y, marker=marker, markersize=5, color=color)
            ax.annotate(name, (x, y), xytext=offset, textcoords="offset points",
                        ha="left" if offset[0] > 0 else "right", color=color, size=7.3,
                        bbox={"facecolor": "white", "pad": .35, "edgecolor": "none"})
    axes[0].set_ylabel("Any invalid version")
    save(fig, "risk")


if __name__ == "__main__":
    data = [read_cohort("factorial-preregistered", "scenario_outcomes.csv"),
            read_cohort("factorial-replication-r2", "scenarios.csv")]
    mechanism()
    effects(data)
    frontier(data)

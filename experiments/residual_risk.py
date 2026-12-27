"""Reanalyze the published perfect-validator replication without generating cases."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import combinations, permutations
from pathlib import Path

from agentlineage import risk_metrics as risk
from agentlineage.artifacts import publish_directory, write_csv, write_json
from agentlineage.cluster_intervals import PairedCase, clustered_interval
from agentlineage.interventions import FACTORIAL_POLICIES
from agentlineage.scenarios import Family
from experiments.factorial_replication import CASES_PER_SEED_FAMILY, INSPECTIONS, REPLICATES, SEEDS


SOURCE = Path("results/factorial-preregistered/scenario_outcomes.csv")
POLICIES = tuple(FACTORIAL_POLICIES)


def read_cases(rows):
    cases = {}
    blocks = Counter()
    for row in rows:
        key, seed, family, policy = row["case"], int(row["seed"]), row["family"], row["policy"]
        if not key or policy not in POLICIES or int(row["inspections"]) != INSPECTIONS:
            raise ValueError("unexpected case, policy or realized inspection cost")
        if key not in cases:
            cases[key] = (seed, family, {})
            blocks[seed, family] += 1
        s, f, cells = cases[key]
        if (s, f) != (seed, family) or policy in cells:
            raise ValueError(f"unpaired or duplicate row for {key}")
        x, c = int(row["remaining_invalid_artifacts"]), float(row["task_completion_rate"])
        if x < 0 or not 0 <= c <= 1:
            raise ValueError("invalid outcome")
        cells[policy] = x, c
    expected = {(seed, family.value): CASES_PER_SEED_FAMILY for seed in SEEDS for family in Family}
    ids = {f"case-{i:04d}" for i in range(sum(expected.values()))}
    if blocks != expected or cases.keys() != ids or any(len(cells) != len(POLICIES) for _, _, cells in cases.values()):
        raise ValueError("incomplete replication or unexpected cohort")
    return cases


def intervals(cases, values):
    paired = tuple(PairedCase(s, f, v) for (s, f, _), v in zip(cases.values(), values, strict=True))
    return clustered_interval(paired, "seed", REPLICATES)


def endpoints(cases, policy):
    counts, rates = zip(*(cells[policy] for _, _, cells in cases.values()))
    return {
        "completion": rates, "mean_invalid": counts,
        "probability_any_invalid": [int(x > 0) for x in counts],
        "probability_severe_failure": [int(x >= 5) for x in counts],
        "joint_safe_completion": [int(x == 0 and c == 1) for x, c in zip(counts, rates, strict=True)],
    }


def paired_intervals(cases):
    data = {policy: endpoints(cases, policy) for policy in POLICIES}
    rows = []
    for reference, policy in combinations(POLICIES, 2):
        for metric, values in data[policy].items():
            deltas = [x - y for x, y in zip(values, data[reference][metric], strict=True)]
            rows.append({"policy": policy, "reference": reference, "metric": metric} | intervals(cases, deltas))
    return rows


def summarize(cases):
    summaries, curves = [], []
    for policy in POLICIES:
        data = endpoints(cases, policy)
        counts = data["mean_invalid"]
        row = {"policy": policy, "cases": len(cases), "inspections_per_case": INSPECTIONS,
               "p95_invalid_artifacts": risk.p95_invalid_artifacts(counts),
               "p99_invalid_artifacts": risk.p99_invalid_artifacts(counts), "cvar_95": risk.cvar_95(counts)}
        for name, values in data.items():
            bounds = intervals(cases, values)
            row[name] = bounds["estimate"]
            for end in ("ci_low", "ci_high"):
                row[f"{name}_{end}"] = bounds[end]
        summaries.append(row)
        curves.extend({"policy": policy, "threshold": k, "probability_at_least": p}
                      for k, p in risk.exceedance_curve(counts))
    front = risk.pareto_front({r["policy"]: (r["completion"], r["probability_any_invalid"]) for r in summaries})
    for row in summaries:
        row["pareto"] = row["policy"] in front
    return summaries, curves


def comparisons(cases):
    pairs, losses = [], []
    for policy, reference in permutations(POLICIES, 2):
        identity = {"policy": policy, "reference": reference}
        signs, categories = Counter(), Counter()
        counts, baseline = [], []
        for case, (seed, family, cells) in cases.items():
            x, c = cells[policy]
            y, d = cells[reference]
            counts.append(x)
            baseline.append(y)
            signs[(x > y) - (x < y)] += 1
            category = risk.dominance(x - y, c - d)
            categories[category] += 1
            if x > y or c < d:
                losses.append(identity | {"case": case, "seed": seed, "family": family,
                              "inspections_each": INSPECTIONS, "invalid": x, "reference_invalid": y,
                              "completion": c, "reference_completion": d, "extra_invalid": x - y,
                              "completion_delta": c - d, "joint": category})
        pairs.append(identity | {"fewer_invalid": signs[-1], "equal_invalid": signs[0], "more_invalid": signs[1],
                     "worst_case_regret": risk.worst_case_regret(counts, baseline)}
                     | {key: categories[key] for key in ("dominates", "dominated", "tie", "tradeoff")})
    return pairs, losses


def plot(out, summaries, curves):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter, MaxNLocator

    colors = ("#B64B22", "#784D98", "#087E82", "#2358AC")
    labels = ("Local", "Local + descendants", "Withdraw only", "Targeted")
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 5.1))
    fig.subplots_adjust(left=.085, right=.97, top=.80, bottom=.24, wspace=.32)
    fig.text(.085, .92, "Completion and residual contamination", fontsize=18, weight="bold")
    fig.text(.085, .86, "Exploratory analysis of 1,500 scenarios  /  30 seed blocks  /  8 inspections per policy and case",
             color="#354757", fontsize=10)
    frontier = sorted((r["completion"], r["probability_any_invalid"]) for r in summaries if r["pareto"])
    left.plot(*zip(*frontier), "--", color="#6B7280", lw=1.5, zorder=1)
    for row, color, label in zip(summaries, colors, labels, strict=True):
        x, y = row["completion"], row["probability_any_invalid"]
        left.errorbar(x, y, xerr=[[x-row["completion_ci_low"]], [row["completion_ci_high"]-x]],
                      yerr=[[y-row["probability_any_invalid_ci_low"]], [row["probability_any_invalid_ci_high"]-y]],
                      fmt="o", ms=8, elinewidth=1.4, capsize=4, color=color)
        data = [r for r in curves if r["policy"] == row["policy"]]
        right.step([r["threshold"] for r in data], [r["probability_at_least"] for r in data],
                   where="post", label=label, color=color, lw=2)
    for axis in (left, right):
        axis.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", alpha=.2)
    left.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    left.xaxis.set_major_locator(MaxNLocator(5))
    left.set(xlabel="Mean completion", ylabel="Probability of any invalid artifact")
    right.set(xlabel="Residual count threshold (k)", ylabel="Probability of at least k invalid artifacts",
              xlim=(1, max(r["threshold"] for r in curves)), ylim=(0, .65))
    right.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=7))
    right.legend(frameon=False, loc="upper right")
    fig.text(.085, .06, "Bars show marginal 95% seed-block intervals. The dashed segment connects nondominated policy means.",
             fontsize=10, color="#354757")
    fig.savefig(out / "pareto.png", dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a fresh directory")
    with SOURCE.open(encoding="utf-8", newline="") as stream:
        cases = read_cases(csv.DictReader(stream))
    summaries, curves = summarize(cases)
    pairs, losses = comparisons(cases)
    with publish_directory(args.output) as out:
        write_csv(out / "metrics.csv", summaries)
        write_csv(out / "exceedance.csv", curves)
        write_csv(out / "pairs.csv", pairs)
        write_csv(out / "paired_intervals.csv", paired_intervals(cases))
        write_csv(out / "degradations.csv", losses)
        write_json(out / "metadata.json", {"classification": "exploratory_retrospective", "source": SOURCE.as_posix(),
                   "sha256": sha256(SOURCE.read_bytes()).hexdigest(), "blocks": len(SEEDS), "replicates": REPLICATES,
                   "bootstrap_seed": 213, "threshold_inclusive": 5, "cases": len(cases)})
        if args.plot:
            plot(out, summaries, curves)


if __name__ == "__main__":
    main()

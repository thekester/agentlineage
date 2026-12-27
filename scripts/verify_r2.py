"""Check both R2 decisions directly from the 6,000 saved outcomes without running agents."""
from collections import Counter, defaultdict
import csv
import json
from math import isclose
from pathlib import Path
from random import Random
from statistics import mean

ROOT = Path(__file__).resolve().parents[1] / "results/factorial-replication-r2"
COMMIT = "9bfbf8abfcfbc0bc791febebb4f6da3cf278e731"
POLICIES = ("local", "local_with_descendants", "withdraw_only", "targeted")


def check():
    metadata = json.loads((ROOT / "metadata.json").read_bytes())
    if (metadata["protocol_commit"] != COMMIT or metadata["excluded_cases"] or
            metadata["validator"] != {"false_positive": .02, "false_negative": .1}):
        raise ValueError("Unexpected protocol")
    cases = defaultdict(dict)
    with (ROOT / "scenarios.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = int(r["seed"]), r["family"], r["case"]
            if r["policy"] in cases[key] or r["inspections"] != "8" or r["decision_clock"] != "21":
                raise ValueError("Duplicate arm, wrong timing or cost")
            cases[key][r["policy"]] = float(r["task_completion_rate"]), int(r["remaining_invalid_artifacts"])
    counts = Counter((seed, family) for seed, family, _ in cases)
    if (len(cases) != 1500 or len({c for _, _, c in cases}) != 1500 or len({f for _, f in counts}) != 5
            or {s for s, _ in counts} != set(range(43101, 43131)) or set(counts.values()) != {10}):
        raise ValueError("Unbalanced cohort")
    blocks = defaultdict(list)
    for (seed, _, _), arms in cases.items():
        if set(arms) != set(POLICIES):
            raise ValueError("Incomplete pairing")
        a, b, c, d = (arms[k] for k in POLICIES)
        blocks[seed].append(((c[0] - a[0] + d[0] - b[0]) / 2, d[1] - c[1]))
    decisions = json.loads((ROOT / "decisions.json").read_bytes())
    if len(decisions) != 2:
        raise ValueError("Expected two decisions")
    for pos, (name, threshold) in enumerate((("continue_agent_main", .02), ("withdraw_with_agent_continuing", -.1))):
        values = [mean(pair[pos] for pair in block) for block in blocks.values()]
        rng = Random(213)
        draws = sorted(sum(rng.choices(values, k=30)) / 30 for _ in range(20000))
        low, high = (draws[round(19999 * p)] for p in (.025, .975))
        row = decisions[pos]
        bound = high if pos else low
        passed = bound < threshold if pos else bound > threshold
        expected = dict(estimate=mean(values), ci_low=low, ci_high=high, adjusted_one_sided_bound=bound,
                        threshold=threshold, adjusted_tail=.025, n=1500, seed_blocks=30)
        if (row["contrast"] != name or row["passes"] != passed or
                any(not isclose(row[k], v, rel_tol=0, abs_tol=1e-12) for k, v in expected.items())):
            raise ValueError(f"Decision mismatch for {name}")
        print(name, mean(values), low, high, passed)
    for policy in POLICIES:
        print(policy, "any invalid", sum(a[policy][1] > 0 for a in cases.values()),
              "complete and clean", sum(a[policy] == (1., 0) for a in cases.values()))


if __name__ == "__main__":
    check()

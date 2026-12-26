"""Reproduce the two immutable v0.1.0 CPU runs from a local Git archive."""

import argparse
import csv
import hashlib
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile


BASELINE = "d7f4d65209ddf0943db76c887951a218cfb714de"
FILES = ("ground_truth.jsonl", "metadata.json", "paired_differences.csv", "scenario_metrics.csv",
         "summary.csv", "traces.jsonl")
RUNS = {"reference": (), "noisy": ("--false-positive-rate", "0.02", "--false-negative-rate", "0.10")}


def compare_file(original: Path, regenerated: Path) -> dict:
    old, new = original.read_bytes(), regenerated.read_bytes()
    match = old == new
    result = {"byte_equal": match, "reference_sha256": hashlib.sha256(old).hexdigest(),
              "regenerated_sha256": hashlib.sha256(new).hexdigest()}
    if original.suffix == ".csv":
        left, right = (list(csv.reader(data.decode("utf-8").splitlines())) for data in (old, new))
        same_structure = len(left) == len(right) and left[0] == right[0]
        deltas = []
        if same_structure:
            for expected, observed in zip(left[1:], right[1:], strict=True):
                if len(expected) != len(observed):
                    same_structure = False
                    break
                for a, b in zip(expected, observed, strict=True):
                    if a == b:
                        continue
                    try:
                        delta = abs(float(a) - float(b))
                        if isfinite(delta):
                            deltas.append(delta)
                        else:
                            same_structure = False
                    except ValueError:
                        same_structure = False
        result.update(rows=len(right) - 1, same_structure=same_structure,
                      max_absolute_numeric_delta=max(deltas, default=0.0) if same_structure else None)
    return result


def timed(command: list[str], cwd: Path) -> dict:
    start = perf_counter()
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=True)
    return {"command": ["python", *command[1:]], "wall_seconds": round(perf_counter() - start, 3),
            "stdout": result.stdout, "stderr": result.stderr, "exit_code": result.returncode}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new JSON report path")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a new JSON report path")

    archive = subprocess.check_output(["git", "archive", "--format=zip", BASELINE])
    report = {"baseline": BASELINE, "python": platform.python_version(), "platform": platform.platform(), "runs": {}}
    with TemporaryDirectory(prefix="agentlineage-baseline-") as temporary:
        snapshot = Path(temporary)
        with ZipFile(BytesIO(archive)) as bundle:
            bundle.extractall(snapshot)
        report["tests"] = timed([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], snapshot)
        for name, options in RUNS.items():
            relative = Path("reproduction") / name
            measured = timed([sys.executable, "-m", "agentlineage", "--output", relative.as_posix(), *options], snapshot)
            measured["files"] = {filename: compare_file(snapshot / "results" / name / filename,
                                                        snapshot / relative / filename) for filename in FILES}
            report["runs"][name] = measured
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(report, indent=2) + "\n")
    print(f"Recorded both runs from {BASELINE} in {args.output}")
    for run in report["runs"].values():
        for match in run["files"].values():
            if not match["byte_equal"] and (not match.get("same_structure") or match["max_absolute_numeric_delta"] > 1e-12):
                raise SystemExit("Baseline reproduction differs beyond the documented CSV tolerance.")


if __name__ == "__main__":
    main()

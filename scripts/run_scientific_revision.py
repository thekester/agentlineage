"""Run named local scientific-revision jobs and record their commands and durations."""

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter


FIXTURE = "results/al-02/fixture.jsonl"
ROOT = Path(__file__).resolve().parents[1]
JOBS = ("tests", "attribution", "attribution-noisy", "replay", "source-probe", "sensitivity", "figures")
CONFIRMATION = ("confirm-attribution", "confirm-recovery", "confirm-evaluate")
RESERVED_OPTIONS = ["--seeds", "503", "547", "593", "641", "691"]


def command(job: str, output: Path) -> list[str]:
    dest = (output / job).as_posix()
    if job == "tests":
        return ["-m", "unittest", "discover", "-s", "tests", "-v"]
    if job.startswith("attribution"):
        options = ["--false-positive-rate", "0.02", "--false-negative-rate", "0.10"] if job.endswith("noisy") else []
        return ["-m", "agentlineage", "--output", dest, *options]
    if job == "sensitivity":
        return ["-m", "agentlineage.sensitivity", "--output", dest]
    if job == "figures":
        return ["paper/figures.py", "--revision", output.as_posix()]
    if job in CONFIRMATION[:2]:
        module = "agentlineage" if job == "confirm-attribution" else "agentlineage.sensitivity"
        scope = ["--attribution-only", "--bootstrap", "10000"] if job == "confirm-attribution" else ["--matched-recovery-only"]
        return ["-m", module, *RESERVED_OPTIONS, *scope, "--output", dest]
    if job == "confirm-evaluate":
        return ["-m", "agentlineage.confirmation", "--attribution", (output / "confirm-attribution").as_posix(),
                "--recovery", (output / "confirm-recovery").as_posix(), "--output", (output / "decisions.json").as_posix()]
    study = ["-m", "agentlineage.model_study", "--output", dest,
             "--fixture", FIXTURE, "--device", "cpu", "--workers", "2"]
    if job == "replay":
        return [*study, "--repeat-inputs", "--interactive"]
    return [*study, "--models", "smollm2:135m", "--prompts", "original", "linebreaks", "numbered",
            "rules_reversed", "schema_reversed", "neutral"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/scientific-revision"))
    parser.add_argument("--phase", choices=(*JOBS, *CONFIRMATION), nargs="+", default=JOBS)
    args = parser.parse_args()
    if any(job in CONFIRMATION for job in args.phase) and (any(job in JOBS for job in args.phase)
                                                          or args.output == Path("results/scientific-revision")):
        parser.error("run confirmation separately and specify its own output directory")
    output = args.output.resolve()
    try:
        output = output.relative_to(ROOT)
    except ValueError:
        pass
    timings = ROOT / output / "timings"
    timings.mkdir(parents=True, exist_ok=True)
    for job in args.phase:
        record = timings / f"{job}.json"
        if record.exists():
            parser.error(f"timing already exists for {job}; use a fresh output directory")
        instruction = command(job, output)
        print(subprocess.list2cmdline(["python", *instruction]), flush=True)
        start = perf_counter()
        with subprocess.Popen([sys.executable, *instruction], cwd=ROOT, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True) as process:
            lines = []
            for line in process.stdout:
                lines.append(line)
                print(line, end="", flush=True)
            exit_code = process.wait()
        contents = {"command": ["python", *instruction], "wall_seconds": round(perf_counter() - start, 3),
                    "python": platform.python_version(), "platform": platform.platform(), "exit_code": exit_code,
                    "output": "".join(lines)}
        with record.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(contents, indent=2) + "\n")
        if exit_code:
            raise SystemExit(exit_code)


if __name__ == "__main__":
    main()

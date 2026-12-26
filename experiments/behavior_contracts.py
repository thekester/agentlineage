"""Export paired trace fixtures for four MAST-inspired failure modes."""

import argparse
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from agentlineage.artifacts import publish_directory, write_csv, write_json, write_jsonl
from agentlineage.behavior_contract import Accept, Deliver, Receipt, Verify, assess


def fixtures():
    previous = Receipt("supplier", "worker", 1, 5, "kg")
    required = Receipt("supplier", "worker", 2, 8, "kg")
    invalid = Receipt("supplier", "worker", 2, 8, "box")
    other_recipient = Receipt("supplier", "reviewer", 2, 8, "kg")
    prior_delivery = Deliver("worker", 1)
    current_delivery = Deliver("worker", 2)
    quantity = Verify("reviewer", "quantity", True)
    unit = Verify("reviewer", "unit", True)
    rejected_unit = Verify("reviewer", "unit", False)
    approve, reject = Accept("worker", True), Accept("worker", False)
    return {
        "clean": (previous, required, current_delivery, quantity, unit, approve),
        "ignored_acknowledged_revision": (previous, required, prior_delivery, quantity, unit, approve),
        "revision_acknowledged_after_delivery": (previous, prior_delivery, required, quantity, unit, approve),
        "revision_acknowledged_by_other_role": (previous, other_recipient, prior_delivery, quantity, unit, approve),
        "premature_acceptance": (previous, required, approve),
        "incomplete_verification": (previous, required, current_delivery, quantity, approve),
        "incorrect_unit_verdict": (previous, invalid, current_delivery, quantity, unit, approve),
        "correct_rejection": (previous, invalid, current_delivery, quantity, rejected_unit, reject),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a new fixture output directory")
    started = perf_counter()
    rows, trace_rows, annotations = [], [], []
    for case, events in fixtures().items():
        result = assess(events, required_version=2)
        rows.append({"case": case, "events": len(events), "deliverable_valid": result.deliverable_valid,
                     "completed_contract": result.completed_contract, "supported_issue_count": len(result.issues),
                     "codes": " ".join(issue.code for issue in result.issues)})
        trace_rows.append({"case": case, "required_version": 2,
                           "events": [{"step": step, "kind": type(event).__name__} | asdict(event)
                                      for step, event in enumerate(events)]})
        annotations.append({"case": case, "issues": [asdict(issue) for issue in result.issues]})
    with publish_directory(args.output) as stage:
        write_csv(stage / "outcomes.csv", rows)
        write_jsonl(stage / "traces.jsonl", trace_rows)
        write_jsonl(stage / "annotations.jsonl", annotations)
        write_json(stage / "metadata.json", {"classification": "scripted_contract_fixtures", "cases": len(rows),
                   "required_version": 2, "required_checks": ["quantity", "unit"],
                   "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Checked {len(rows)} controlled behavior traces")


if __name__ == "__main__":
    main()

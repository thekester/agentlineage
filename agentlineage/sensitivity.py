import argparse
from collections import defaultdict
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from platform import python_version
from statistics import mean

from .artifacts import publish_directory, write_csv, write_json, write_jsonl
from .benchmark import RECOVERY_BUDGET, RECOVERY_LATENCY, RECOVERY_OUTCOMES, bootstrap_interval, detection_metrics, recovery_metrics
from .monitoring import BUDGETS, INSPECTION_POLICIES, OnlineInspector, inspect, inspect_online, partial_plan, select_inspections
from .recovery import RECOVERY_POLICIES, recover
from .scenarios import DEFAULT_SEEDS, Plan, execute, generate_scenarios
from .workloads import SEMANTIC_KINDS, TOPOLOGIES, make_plan, placement_pair, semantic_trace


@dataclass(frozen=True)
class Setting:
    agents: int = 4
    publications: int = 40
    latency: int = 2


REFERENCE = Setting()
SETTINGS = (
    REFERENCE,
    *(replace(REFERENCE, agents=agents) for agents in (2, 8, 16)),
    *(replace(REFERENCE, publications=publications) for publications in (20, 80)),
    *(replace(REFERENCE, latency=latency) for latency in (0, 1, 4, 8)),
)


def _mean_rows(rows: list[dict], keys: tuple[str, ...], metrics: tuple[str, ...]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[key] for key in keys)].append(row)
    result = []
    for dimensions, group in groups.items():
        fields = dict(zip(keys, dimensions, strict=True))
        for metric in metrics:
            values = [row[metric] for row in group if row[metric] is not None]
            result.append(fields | {"metric": metric, "n": len(values), "estimate": mean(values) if values else None})
    return result


def _paired(rows, dimensions, index, left, right, metrics, strata_key, bootstrap):
    groups = defaultdict(dict)
    for row in rows:
        group = tuple(row[key] for key in dimensions)
        groups[group][row["case"], row[index]] = row
    results = []
    for group, values in groups.items():
        fields = dict(zip(dimensions, group, strict=True))
        for metric in metrics:
            strata = defaultdict(list)
            for (case, level), baseline in values.items():
                if level != right:
                    continue
                treatment = values[case, left]
                before, after = baseline[metric], treatment[metric]
                if before is not None and after is not None:
                    strata[baseline[strata_key]].append(after - before)
            results.append(fields | {"treatment": left, "baseline": right, "metric": metric}
                           | bootstrap_interval(strata, bootstrap))
    return results


def topology_runs(seeds: tuple[int, ...]):
    topology, information, interventions = [], [], []
    for setting in SETTINGS:
        for shape in TOPOLOGIES:
            for seed in seeds:
                plan = make_plan(shape, setting.agents, setting.publications, seed)
                case_key = f"{shape}/{seed}/{setting.agents}/{setting.publications}/{setting.latency}"
                schedule_seed = f"{shape}/{seed}/{REFERENCE.agents}/{setting.publications}/{REFERENCE.latency}"
                cases = placement_pair(plan, seed, case_key)
                policies = (*INSPECTION_POLICIES, "online", "partial") if setting == REFERENCE else INSPECTION_POLICIES
                schedules = {(budget, policy): select_inspections(plan, policy, budget, schedule_seed)
                             for budget in BUDGETS for policy in INSPECTION_POLICIES}
                for placement, case in zip(("conditioned", "uniform"), cases, strict=True):
                    common = asdict(setting) | {"topology": shape, "seed": seed, "placement": placement,
                                                "case": case_key, "schedule_seed": schedule_seed, "origin": case.faults[0],
                                                "affected_publications": sum(bool(roots) for roots in case.origins)}
                    quantities = execute(case)
                    for budget in BUDGETS:
                        for policy in policies:
                            if policy in ("online", "partial"):
                                observations = inspect_online(iter(plan.events), OnlineInspector(len(plan.events), budget),
                                                              quantities.__getitem__, schedule_seed, partial=policy == "partial")
                            else:
                                observations = inspect(quantities, schedules[budget, policy], schedule_seed)
                            metrics = detection_metrics(case, observations)
                            delay = metrics["detection_delay"]
                            row = common | {"budget_pct": budget, "policy": policy,
                                            "mean_slot": mean(observation.step for observation in observations),
                                            "result_delay": None if delay is None else delay + setting.latency} | metrics
                            if policy in INSPECTION_POLICIES:
                                topology.append(row)
                            if setting == REFERENCE and policy in ("periodic", "graph", "online", "partial"):
                                information.append(row)
                    slots = schedules[RECOVERY_BUDGET, "periodic"]
                    for policy in RECOVERY_POLICIES:
                        result = recover(plan, quantities, slots, policy, schedule_seed, latency=setting.latency)
                        interventions.append(common | {"budget_pct": RECOVERY_BUDGET, "policy": policy}
                                             | recovery_metrics(case, result))
    return topology, information, interventions


def equal_cost_runs(seeds: tuple[int, ...] = DEFAULT_SEEDS, *, matched_only: bool = False):
    rows = []
    for case in generate_scenarios(seeds=seeds):
        plan = case.plan
        prefix = Plan(plan.events[:len(plan.events) // 2], plan.deliverables)
        quantities = execute(case)
        key = f"{case.seed}/{case.id}"
        for target in ((8,) if matched_only else (0, 2, 4, 8)):
            if target:
                schedule = select_inspections(prefix, "periodic", 100 * target // len(prefix.events), key)
                barrier = len(prefix.events) - 1 + RECOVERY_LATENCY
                mode = "matched"
            else:
                schedule = select_inspections(plan, "periodic", RECOVERY_BUDGET, key)
                barrier = 0
                mode = "immediate"
            for policy in (("local", "targeted") if matched_only else RECOVERY_POLICIES):
                outcome = recover(plan, quantities, schedule, policy, key, latency=RECOVERY_LATENCY, intervene_at=barrier)
                if target and target != outcome.inspections:
                    raise RuntimeError("recovery comparison lost its equal-cost guarantee")
                rows.append({"case": case.id, "family": case.family, "mode": mode, "planned_inspections": len(schedule),
                             "decision_barrier": barrier, "policy": policy} | recovery_metrics(case, outcome))
    return rows


def semantic_runs(seeds: tuple[int, ...]):
    rows, traces = [], []
    for kind in SEMANTIC_KINDS:
        for seed in seeds:
            trace = semantic_trace(seed, kind)
            case = trace.scenario
            damaged = partial_plan(case.plan, f"semantic/{seed}")
            traces.append({"case": case.id, "kind": kind, "seed": seed, "faults": case.faults,
                           "publications": [asdict(event) | {"lot": asdict(publication.lot),
                                             "correction": publication.correction, "repairs": publication.repairs,
                                             "defects": {field: sorted(roots) for field, roots in publication.defects.items()},
                                             "visible_parents": visible.parents}
                                            for event, publication, visible in zip(case.plan.events, trace.publications,
                                                                                 damaged.events, strict=True)]})
            slots = select_inspections(case.plan, "periodic", RECOVERY_BUDGET, seed)
            for validator in ("quantity_only", "contract"):
                readings = trace.readings(validator)
                detection = detection_metrics(case, inspect(readings, slots, seed))
                for visibility, visible in (("full", case.plan), ("partial", damaged)):
                    for policy in ("local", "targeted"):
                        recovery = recover(case.plan, readings, slots, policy, seed, latency=RECOVERY_LATENCY,
                                           visible_plan=visible)
                        rows.append({"case": case.id, "kind": kind, "seed": seed, "validator": validator,
                                     "visibility": visibility, "policy": policy, "inspection_slots": len(slots),
                                     "inspection_recall": detection["recall"], "origin_recall": detection["origin_recall"],
                                     "partial_corrections": sum(bool(pub.repairs and pub.origins) for pub in trace.publications),
                                     "full_corrections": sum(bool(pub.repairs and not pub.origins) for pub in trace.publications)}
                                    | recovery_metrics(case, recovery))
    return rows, traces


def main() -> None:
    parser = argparse.ArgumentParser(description="Run topology, visibility, equal-cost and semantic-fault audits.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replicates", type=int, default=10, help="replicates per topology and workload setting")
    parser.add_argument("--seeds", type=int, nargs="+", help="explicit seeds for sensitivity and matched recovery")
    parser.add_argument("--bootstrap", type=int, default=500)
    parser.add_argument("--matched-recovery-only", action="store_true", help="only run the fixed eight-inspection comparison")
    args = parser.parse_args()
    if args.output.exists() or min(args.replicates, args.bootstrap) < 1:
        parser.error("use a new output directory and positive counts")
    seeds = tuple(args.seeds) if args.seeds else tuple(
        DEFAULT_SEEDS[index % len(DEFAULT_SEEDS)] + 10_000 * (index // len(DEFAULT_SEEDS))
        for index in range(args.replicates)
    )
    recovery_seeds = tuple(args.seeds) if args.seeds else DEFAULT_SEEDS
    recovery_dimensions = ("mode", "planned_inspections")
    equal_cost = equal_cost_runs(recovery_seeds, matched_only=args.matched_recovery_only)
    if args.matched_recovery_only:
        with publish_directory(args.output) as stage:
            write_csv(stage / "equal_cost.csv", equal_cost)
            write_csv(stage / "equal_cost_summary.csv", _mean_rows(equal_cost, (*recovery_dimensions, "policy"),
                      RECOVERY_OUTCOMES))
            write_json(stage / "metadata.json", {"python": python_version(), "equal_cost_seeds": recovery_seeds,
                       "matched_recovery_only": True, "planned_inspections": 8})
        print(f"Wrote {len(equal_cost)} fixed-cost recovery measurements to {args.output}")
        return

    topology, information, interventions = topology_runs(seeds)
    print(f"Measured {len(topology)} topology and {len(information)} information-policy cases", flush=True)
    semantic, traces = semantic_runs(seeds)
    topology_dimensions = ("topology", "agents", "publications", "latency", "budget_pct", "policy")
    info_dimensions = ("topology", "placement", "budget_pct")
    with publish_directory(args.output) as stage:
        write_csv(stage / "topology.csv", topology)
        write_csv(stage / "topology_summary.csv", _mean_rows(topology, (*topology_dimensions, "placement"),
                  ("recall", "origin_recall", "mean_slot", "result_delay", "affected_publications")))
        write_csv(stage / "placement_differences.csv", _paired(topology, topology_dimensions, "placement",
                  "conditioned", "uniform", ("recall", "origin_recall"), "topology", args.bootstrap))
        write_csv(stage / "information.csv", information)
        write_csv(stage / "information_differences.csv", [row for left, right in
                  (("online", "graph"), ("partial", "online"), ("online", "periodic"))
                  for row in _paired(information, info_dimensions, "policy", left, right,
                                      ("recall", "origin_recall"), "topology", args.bootstrap)])
        write_csv(stage / "topology_recovery.csv", interventions)
        write_csv(stage / "topology_recovery_summary.csv", _mean_rows(interventions, (*topology_dimensions, "placement"),
                  RECOVERY_OUTCOMES))
        write_csv(stage / "equal_cost.csv", equal_cost)
        write_csv(stage / "equal_cost_summary.csv", _mean_rows(equal_cost, (*recovery_dimensions, "policy"),
                  RECOVERY_OUTCOMES))
        write_csv(stage / "equal_cost_differences.csv", _paired(equal_cost, recovery_dimensions, "policy",
                  "targeted", "local", RECOVERY_OUTCOMES, "family", args.bootstrap))
        write_csv(stage / "semantic.csv", semantic)
        write_csv(stage / "semantic_summary.csv", _mean_rows(semantic, ("kind", "validator", "visibility", "policy"),
                  ("inspection_recall", "origin_recall", "partial_corrections", "full_corrections", *RECOVERY_OUTCOMES)))
        write_jsonl(stage / "semantic_traces.jsonl", traces)
        write_json(stage / "metadata.json", {"python": python_version(), "seeds": seeds, "settings": [asdict(s) for s in SETTINGS],
                   "bootstrap_replicates": args.bootstrap, "reference": asdict(REFERENCE), "inspection_budgets": BUDGETS,
                   "edge_keep_probability": .5, "equal_cost_seeds": recovery_seeds})
    print(f"Wrote sensitivity and recovery audit to {args.output}")


if __name__ == "__main__":
    main()

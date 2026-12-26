"""Bootstrap paired scenario contrasts under explicit resampling units."""

from collections import defaultdict
from dataclasses import dataclass
from math import isfinite
from random import Random
from statistics import mean

from .benchmark import bootstrap_interval


@dataclass(frozen=True)
class PairedCase:
    seed: int
    family: str
    value: float


def clustered_interval(cases: tuple[PairedCase, ...], unit: str, replicates: int, tail: float = .025) -> dict:
    if not cases or replicates < 1 or not 0 < tail < .5 or any(not isfinite(case.value) for case in cases):
        raise ValueError("finite paired cases, positive replicates and a valid tail are required")
    if unit == "scenario_stratified":
        strata = defaultdict(list)
        for case in cases:
            strata[case.family].append(case.value)
        return {"clusters": len(cases)} | bootstrap_interval(strata, replicates, tail)
    if unit not in ("seed", "family"):
        raise ValueError(f"unknown cluster unit {unit!r}")

    groups = defaultdict(list)
    for case in cases:
        groups[getattr(case, unit)].append(case.value)
    blocks = [(sum(values), len(values)) for values in groups.values()]
    rng = Random(213)
    draws = []
    for _ in range(replicates):
        selected = rng.choices(blocks, k=len(blocks))
        draws.append(sum(total for total, _ in selected) / sum(count for _, count in selected))
    draws.sort()
    last = len(draws) - 1
    return {"n": len(cases), "clusters": len(blocks), "estimate": mean(case.value for case in cases),
            "ci_low": draws[round(last * tail)], "ci_high": draws[round(last * (1 - tail))]}

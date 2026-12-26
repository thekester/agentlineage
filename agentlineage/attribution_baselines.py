from collections import Counter, deque
from dataclasses import dataclass
from random import Random

from .monitoring import Observation, validated_origin


RANKERS = ("last_writer", "validated", "random_ancestor", "earliest_ancestor", "latest_ancestor",
           "highest_out_degree", "highest_centrality", "time_only", "graph_only")


@dataclass(frozen=True)
class AttributionContext:
    """The visible publication prefix and available validation results at one alert."""

    parents: tuple[tuple[int, ...], ...]
    observations: tuple[Observation, ...]

    def __post_init__(self) -> None:
        if not self.parents or any(not 0 <= parent < step for step, refs in enumerate(self.parents) for parent in refs):
            raise ValueError("parents must refer only to earlier steps in a nonempty publication prefix")
        steps = tuple(item.step for item in self.observations)
        if steps != tuple(sorted(set(steps))) or any(not 0 <= step <= self.alert for step in steps):
            raise ValueError("observations must be unique, ordered steps within the publication prefix")

    @property
    def alert(self) -> int:
        return len(self.parents) - 1


def _distances(edges, node: int) -> dict[int, int]:
    distances = {node: 0}
    pending = deque([node])
    while pending:
        current = pending.popleft()
        for neighbor in edges[current]:
            if neighbor not in distances:
                distances[neighbor] = distances[current] + 1
                pending.append(neighbor)
    return distances


def _undirected(parents, allowed: set[int]):
    edges = [set() for _ in parents]
    for child in allowed:
        for parent in parents[child]:
            if parent in allowed:
                edges[child].add(parent)
                edges[parent].add(child)
    return edges


def rank_origins(context: AttributionContext, policy: str, seed: str | int, *, age: int = 0) -> tuple[int, ...]:
    alert = context.alert
    if policy == "last_writer":
        return (alert,)
    if policy == "validated":
        evidence = {item.step: item.alert for item in context.observations}
        return (validated_origin(context.parents, alert, evidence),)
    if policy == "time_only":
        target = max(0, alert - age)
        return tuple(sorted(range(alert + 1), key=lambda step: (abs(step - target), -step)))

    directed = _distances(context.parents, alert)
    ancestors = sorted(step for step in directed if step != alert)
    rng = Random(f"rank/{seed}/{alert}")
    if policy == "random_ancestor":
        rng.shuffle(ancestors)
    elif policy == "latest_ancestor":
        ancestors.reverse()
    elif policy in ("highest_out_degree", "highest_centrality", "graph_only"):
        rng.shuffle(ancestors)
        if policy == "highest_out_degree":
            degrees = Counter(parent for parents in context.parents for parent in parents)
            score = degrees.__getitem__
        elif policy == "highest_centrality":
            neighbors = _undirected(context.parents, set(directed))
            centrality = {step: sum(1 / distance for distance in _distances(neighbors, step).values() if distance)
                          for step in ancestors}
            score = centrality.__getitem__
        else:
            score = directed.__getitem__
        ancestors.sort(key=score, reverse=True)
    elif policy != "earliest_ancestor":
        raise ValueError(f"unknown attribution ranker {policy!r}")
    return (*ancestors, alert)


def ranking_scores(context: AttributionContext, ranking: tuple[int, ...], origins: frozenset[int]) -> dict:
    hit_rank = next((rank for rank, step in enumerate(ranking, 1) if step in origins), None)
    distance = None
    if ranking and origins:
        edges = _undirected(context.parents, set(range(len(context.parents))))
        distances = _distances(edges, ranking[0])
        distance = min((distances[root] for root in origins if root in distances), default=None)
    return {"prediction": ranking[0] if ranking else None, "rank_of_origin": hit_rank,
            "top1": int(hit_rank == 1), "top3": int(hit_rank is not None and hit_rank <= 3),
            "reciprocal_rank": 1 / hit_rank if hit_rank else 0, "origin_distance": distance,
            "attributed": int(bool(ranking))}

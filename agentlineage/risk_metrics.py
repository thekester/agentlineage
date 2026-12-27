"""Exploratory residual risk on paired, equally weighted scenario outcomes."""

from collections import Counter
from math import ceil, isfinite
from statistics import mean


def _counts(values):
    values = tuple(values)
    if not values or any(type(x) is not int or x < 0 for x in values):
        raise ValueError("expected nonempty nonnegative integer residual counts")
    return values


def probability_severe_failure(values, threshold=5):
    """Inclusive exceedance at an exploratory integer threshold."""
    if type(threshold) is not int or threshold < 1:
        raise ValueError("threshold must be a positive integer")
    return mean(x >= threshold for x in _counts(values))


def probability_any_invalid(values):
    return probability_severe_failure(values, 1)


def exceedance_curve(values):
    """Include the first zero above the empirical maximum."""
    frequencies = Counter(_counts(values))
    n = remaining = frequencies.total()
    for k in range(1, max(frequencies) + 2):
        remaining -= frequencies[k - 1]
        yield k, remaining / n


def p95_invalid_artifacts(values):
    counts = sorted(_counts(values))
    return counts[ceil(len(counts) * .95) - 1]


def p99_invalid_artifacts(values):
    counts = sorted(_counts(values))
    return counts[ceil(len(counts) * .99) - 1]


def cvar_95(values):
    """Mean of the top n/20 observations, splitting ties at the tail boundary."""
    counts = sorted(_counts(values), reverse=True)
    full, remainder = divmod(len(counts), 20)
    return (20 * sum(counts[:full]) + remainder * counts[full]) / len(counts)


def worst_case_regret(values, reference):
    """Maximum excess count over the paired reference, floored at zero."""
    return max(0, max(x - y for x, y in zip(_counts(values), _counts(reference), strict=True)))


def joint_safe_completion(values, completion):
    rates = tuple(completion)
    if any(not isfinite(x) or not 0 <= x <= 1 for x in rates):
        raise ValueError("completion must be a finite fraction")
    return mean(x == 0 and rate == 1 for x, rate in zip(_counts(values), rates, strict=True))


def dominance(dx, dc):
    """Compare candidate minus reference on residual count and completion."""
    if dx == dc == 0:
        return "tie"
    if dx <= 0 <= dc:
        return "dominates"
    if dc <= 0 <= dx:
        return "dominated"
    return "tradeoff"


def pareto_front(points):
    """Return labels of nondominated (completion, risk) pairs, retaining ties."""
    return {key for key, (completion, risk) in points.items()
            if not any(dominance(r - risk, c - completion) == "dominates"
                       for c, r in points.values())}

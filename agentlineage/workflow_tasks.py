"""Synthetic, two-stage function and CSV workflows over bounded operations."""

from collections.abc import Callable
import csv
from dataclasses import dataclass
from io import StringIO
from itertools import permutations
import json
from random import Random

from .workflow_reference import reference_csv, reference_software


@dataclass(frozen=True)
class Operation:
    requirement: str
    apply: Callable


@dataclass(frozen=True)
class Environment:
    name: str
    operations: dict[str, Operation]
    fixture: Callable[[Random], tuple]
    display: Callable[[tuple], str]
    reference: Callable[[str, tuple], tuple]


@dataclass(frozen=True)
class Task:
    id: str
    steps: tuple[str, str]
    inputs: tuple
    intermediate: tuple
    expected: tuple


def _map_int(transform: Callable[[int], int]) -> Callable:
    return lambda values: tuple(map(transform, values))


def _software_fixture(rng: Random) -> tuple[int, ...]:
    return (-12, -5, -1, 0, 1, 3, 8, 18, *(rng.randint(-30, 30) for _ in range(8)))


SOFTWARE = Environment("software", {
    "offset": Operation("Add 3 to every integer.", _map_int(lambda n: n + 3)),
    "scale": Operation("Double every integer.", _map_int(lambda n: n * 2)),
    "non_negative": Operation("Replace all negative integers with zero.", _map_int(lambda n: max(0, n))),
    "cap": Operation("Replace values above 10 with 10.", _map_int(lambda n: min(10, n))),
    "magnitude": Operation("Use the absolute magnitude of each integer.", _map_int(abs)),
    "halves": Operation("Divide by two, using the floor for negative or odd values.", _map_int(lambda n: n // 2)),
    "invert": Operation("Reverse the sign of each integer.", _map_int(lambda n: -n)),
    "parity": Operation("Return 1 for odd integers and 0 for even integers.", _map_int(lambda n: n % 2)),
    "remainder": Operation("Return each integer's nonnegative remainder modulo 7.", _map_int(lambda n: n % 7)),
    "squared": Operation("Multiply each integer by itself.", _map_int(lambda n: n * n)),
    "strict_positive": Operation("Return 1 for positive integers and 0 for zero or negative integers.",
                                 _map_int(lambda n: int(n > 0))),
}, _software_fixture, json.dumps, reference_software)


def _csv_fixture(rng: Random) -> tuple[tuple, ...]:
    rows = ((" C02", " Paid ", 3, 120), ("A01", "paid", 0, 200), ("c02", "paid", -2, 95),
             ("A01", "pending", 4, -50), ("Z11", "refund", 1, 0), ("B03", "paid", 8, 15),
             ("b03 ", "refund", 2, 200), ("H10", "paid", 5, 50), ("a01", "Paid", -1, 120))
    variation = [(code, state, units, cents + rng.randint(0, 9) if cents > 0 else cents)
                 for code, state, units, cents in rows]
    rng.shuffle(variation)
    return tuple(variation)


def _csv_text(rows: tuple[tuple, ...]) -> str:
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("customer_code", "status", "units", "cents"))
    writer.writerows(rows)
    return output.getvalue()


def _first_per_code(rows: tuple[tuple, ...]) -> tuple[tuple, ...]:
    seen = {}
    for row in rows:
        seen.setdefault(row[0], row)
    return tuple(seen.values())


CSV = Environment("csv", {
    "normalize_code": Operation("Trim surrounding spaces and uppercase every customer code.",
                                lambda rows: tuple((code.strip().upper(), *rest) for code, *rest in rows)),
    "normalize_status": Operation("Trim surrounding spaces and lowercase every status.",
                                  lambda rows: tuple((code, status.strip().lower(), units, cents)
                                                     for code, status, units, cents in rows)),
    "paid_rows": Operation("Keep rows whose status exactly equals the lowercase string paid.",
                           lambda rows: tuple(row for row in rows if row[1] == "paid")),
    "positive_units": Operation("Keep rows whose units value is strictly positive.",
                                 lambda rows: tuple(row for row in rows if row[2] > 0)),
    "positive_cents": Operation("Keep rows whose cents value is strictly positive.",
                                 lambda rows: tuple(row for row in rows if row[3] > 0)),
    "unique_code": Operation("Keep just the first row for each exact customer code.", _first_per_code),
    "sort_code": Operation("Sort rows by exact customer code in ascending character order, preserving ties.",
                           lambda rows: tuple(sorted(rows, key=lambda row: row[0]))),
    "sort_units": Operation("Sort rows by unit count from largest to smallest, preserving ties.",
                            lambda rows: tuple(sorted(rows, key=lambda row: -row[2]))),
    "reverse_rows": Operation("Reverse the current order of the rows.", lambda rows: rows[::-1]),
    "first_three": Operation("Keep only the first three rows in their current order.", lambda rows: rows[:3]),
    "drop_first": Operation("Remove the first row in the current order.", lambda rows: rows[1:]),
    "sort_cents": Operation("Sort rows from the highest cents to the lowest, preserving ties.",
                             lambda rows: tuple(sorted(rows, key=lambda row: -row[3]))),
    "code_a": Operation("Keep rows whose exact customer code starts with capital A.",
                        lambda rows: tuple(row for row in rows if row[0].startswith("A"))),
    "discount": Operation("Subtract 75 cents from each cents value, with a minimum of zero.",
                          lambda rows: tuple((code, status, units, max(0, cents - 75))
                                             for code, status, units, cents in rows)),
    "add_fee": Operation("Add 60 cents to the cents value of every row.",
                         lambda rows: tuple((code, status, units, cents + 60) for code, status, units, cents in rows)),
    "line_total": Operation("Replace cents with units multiplied by the current cents.",
                            lambda rows: tuple((code, status, units, units * cents)
                                               for code, status, units, cents in rows)),
    "reset_refund_units": Operation("Set units to zero when status is exactly refund.",
                                    lambda rows: tuple((code, status, 0 if status == "refund" else units, cents)
                                                       for code, status, units, cents in rows)),
}, _csv_fixture, _csv_text, reference_csv)


def build_tasks(environment: Environment, count: int = 50) -> tuple[Task, ...]:
    if count < 1:
        raise ValueError("a positive task count is required")
    rng = Random(f"workflow-pilot/18079/{environment.name}")
    pairs = list(permutations(environment.operations, 2))
    rng.shuffle(pairs)
    tasks = []
    for first, second in pairs:
        inputs = environment.fixture(rng)
        intermediate = environment.reference(first, inputs)
        expected = environment.reference(second, intermediate)
        reversed_output = environment.reference(first, environment.reference(second, inputs))
        if inputs == intermediate or intermediate == expected or expected == reversed_output:
            continue
        tasks.append(Task(f"{environment.name}-{len(tasks) + 1:02d}", (first, second), inputs, intermediate, expected))
        if len(tasks) == count:
            return tuple(tasks)
    raise ValueError(f"only {len(tasks)} distinct order-sensitive workflows are available")


def execute_task(environment: Environment, task: Task, workflow: tuple[str, str]) -> tuple:
    first, second = (environment.operations[action].apply for action in workflow)
    return second(first(task.inputs))

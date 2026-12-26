"""Reference task semantics independent of the selectable runtime operations."""


INTEGER_RULES = {
    "offset": lambda value: value + 3,
    "scale": lambda value: value + value,
    "non_negative": lambda value: 0 if value < 0 else value,
    "cap": lambda value: 10 if value > 10 else value,
    "magnitude": lambda value: -value if value < 0 else value,
    "halves": lambda value: divmod(value, 2)[0],
    "invert": lambda value: 0 - value,
    "parity": lambda value: divmod(value, 2)[1],
    "remainder": lambda value: divmod(value, 7)[1],
    "squared": lambda value: value**2,
    "strict_positive": lambda value: 1 if value > 0 else 0,
}


def reference_software(action: str, values: tuple[int, ...]) -> tuple[int, ...]:
    rule = INTEGER_RULES[action]
    return tuple(rule(value) for value in values)


def reference_csv(action: str, rows: tuple[tuple, ...]) -> tuple[tuple, ...]:
    match action:
        case "normalize_code":
            return tuple((code.strip().upper(), status, units, cents) for code, status, units, cents in rows)
        case "normalize_status":
            return tuple((row[0], row[1].strip().lower(), row[2], row[3]) for row in rows)
        case "paid_rows":
            return tuple((code, status, units, cents) for code, status, units, cents in rows if status == "paid")
        case "positive_units":
            return tuple((code, status, units, cents) for code, status, units, cents in rows if units > 0)
        case "positive_cents":
            return tuple((code, status, units, cents) for code, status, units, cents in rows if cents > 0)
        case "unique_code":
            first_indices = {rows[index][0]: index for index in range(len(rows) - 1, -1, -1)}
            return tuple(rows[index] for index in sorted(first_indices.values()))
        case "sort_code":
            order = sorted(range(len(rows)), key=lambda index: (rows[index][0], index))
            return tuple(rows[index] for index in order)
        case "sort_units" | "sort_cents":
            column = 2 if action == "sort_units" else 3
            order = sorted(range(len(rows)), key=lambda index: (rows[index][column], -index), reverse=True)
            return tuple(rows[index] for index in order)
        case "reverse_rows":
            return tuple(reversed(rows))
        case "first_three":
            return tuple(row for index, row in enumerate(rows) if index < 3)
        case "drop_first":
            return tuple(row for index, row in enumerate(rows) if index > 0)
        case "code_a":
            return tuple(row for row in rows if row[0][:1] == "A")
        case "discount":
            return tuple((row[0], row[1], row[2], row[3] - 75 if row[3] > 75 else 0) for row in rows)
        case "add_fee":
            return tuple((row[0], row[1], row[2], 60 + row[3]) for row in rows)
        case "line_total":
            return tuple((row[0], row[1], row[2], row[3] * row[2]) for row in rows)
        case "reset_refund_units":
            return tuple((row[0], row[1], row[2] if row[1] != "refund" else 0, row[3]) for row in rows)
    raise KeyError(action)

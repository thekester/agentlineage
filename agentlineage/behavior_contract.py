"""Check trace evidence for specific failure modes in a synthetic lot handoff."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Receipt:
    sender: str
    recipient: str
    version: int
    quantity: int
    unit: str


@dataclass(frozen=True)
class Deliver:
    actor: str
    input_version: int


@dataclass(frozen=True)
class Verify:
    actor: str
    field: str
    verdict: bool


@dataclass(frozen=True)
class Accept:
    actor: str
    approved: bool


Action = Receipt | Deliver | Verify | Accept
REQUIRED_CHECKS = ("quantity", "unit")


@dataclass(frozen=True)
class Issue:
    code: str
    step: int
    evidence_steps: tuple[int, ...]
    fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class Assessment:
    deliverable_valid: bool
    completed_contract: bool
    issues: tuple[Issue, ...]


def assess(actions: tuple[Action, ...], *, required_version: int) -> Assessment:
    if not actions or not isinstance(actions[-1], Accept) or any(isinstance(action, Accept) for action in actions[:-1]):
        raise ValueError("a trace requires a single terminal acceptance decision")
    receipts: dict[tuple[str, int], tuple[int, Receipt]] = {}
    delivered: tuple[int, Receipt] | None = None
    checks: dict[str, bool] = {}
    issues = []
    for step, action in enumerate(actions[:-1]):
        if isinstance(action, Receipt):
            key = action.recipient, action.version
            previous = receipts.get(key)
            if previous is not None and previous[1] != action:
                raise ValueError("an acknowledged version cannot change in place")
            receipts.setdefault(key, (step, action))
        elif isinstance(action, Deliver):
            consumed = receipts.get((action.actor, action.input_version))
            if consumed is None:
                raise ValueError("delivery must identify an acknowledged input version")
            required = receipts.get((action.actor, required_version))
            if action.input_version != required_version and required is not None and required[1].sender != action.actor:
                issues.append(Issue("2.5", step, (consumed[0], required[0], step)))
            delivered = step, consumed[1]
            checks.clear()
        elif isinstance(action, Verify):
            if delivered is None or action.field not in REQUIRED_CHECKS:
                raise ValueError("verification requires a current deliverable and a specified field")
            delivered_step, receipt = delivered
            expected = receipt.quantity >= 0 if action.field == "quantity" else receipt.unit == "kg"
            if action.verdict != expected:
                issues.append(Issue("3.3", step, (delivered_step, step), (action.field,)))
            checks[action.field] = action.verdict and expected
        else:
            raise ValueError("unknown trace action")

    decision_step = len(actions) - 1
    approved = actions[-1].approved
    if delivered is None:
        if approved:
            issues.append(Issue("3.1", decision_step, (decision_step,)))
        return Assessment(False, False, tuple(issues))

    delivered_step, receipt = delivered
    missing = tuple(field for field in REQUIRED_CHECKS if field not in checks)
    if approved and missing:
        issues.append(Issue("3.2", decision_step, (delivered_step, decision_step), missing))
    valid = receipt.version == required_version and receipt.quantity >= 0 and receipt.unit == "kg"
    return Assessment(valid, approved and valid and not missing and all(checks.values()), tuple(issues))

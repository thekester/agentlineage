from dataclasses import dataclass


@dataclass(frozen=True)
class InterventionPolicy:
    stop_agent: bool
    withdraw_descendants: bool
    withdraw_detected: bool = True


FACTORIAL_POLICIES = {
    "local": InterventionPolicy(stop_agent=True, withdraw_descendants=False),
    "local_with_descendants": InterventionPolicy(stop_agent=True, withdraw_descendants=True),
    "withdraw_only": InterventionPolicy(stop_agent=False, withdraw_descendants=False),
    "targeted": InterventionPolicy(stop_agent=False, withdraw_descendants=True),
}

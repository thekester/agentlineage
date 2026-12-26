import unittest

from agentlineage.monitoring import Observation, attribute, inspect, select_inspections
from agentlineage.recovery import recover
from agentlineage.scenarios import Event, Plan


PLAN = Plan(
    (
        Event(0, "intake", "reference", 1, ()),
        Event(1, "review", "lot", 1, (0,)),
        Event(2, "assembly", "derived", 1, (1,)),
        Event(3, "dispatch", "independent", 1, ()),
        Event(4, "intake", "lot", 2, (0,)),
    ),
    frozenset({"lot", "derived", "independent"}),
)
QUANTITIES = (2, -1, -1, 7, 2)


class PolicyTests(unittest.TestCase):
    def test_attribution_uses_past_validation_to_trace_a_detected_descendant(self):
        observations = inspect(QUANTITIES, (0, 1, 2, 4), seed=13)
        self.assertEqual(observations, (Observation(0, False), Observation(1, True),
                                       Observation(2, True), Observation(4, False)))
        self.assertEqual(attribute(PLAN, observations, "last_writer", seed=13)[2], 2)
        self.assertEqual(attribute(PLAN, observations, "chronological", seed=13)[2], 0)
        self.assertEqual(attribute(PLAN, observations, "validated", seed=13)[2], 1)

    def test_every_policy_uses_the_same_rounded_budget(self):
        for strategy in ("random", "periodic", "graph"):
            self.assertEqual(len(select_inspections(PLAN, strategy, 20, seed=13)), 1)
            self.assertEqual(select_inspections(PLAN, strategy, 100, seed=13), tuple(range(5)))

    def test_targeted_recovery_keeps_a_clean_revision_after_the_first_alert(self):
        targeted = recover(PLAN, QUANTITIES, (1,), "targeted", seed=13)
        global_stop = recover(PLAN, QUANTITIES, (1,), "global", seed=13)
        local_stop = recover(PLAN, QUANTITIES, (1,), "local", seed=13)
        self.assertEqual(targeted.active_steps, frozenset({0, 3, 4}))
        self.assertEqual(targeted.skipped, frozenset({2}))
        self.assertEqual(global_stop.active_steps, frozenset({0}))
        self.assertEqual(local_stop.active_steps, frozenset({0, 3, 4}))

    def test_targeted_recovery_withdraws_previously_published_descendants(self):
        targeted = recover(PLAN, QUANTITIES, (2,), "targeted", seed=13)
        self.assertEqual(targeted.withdrawn, frozenset({2}))
        self.assertEqual(targeted.active_steps, frozenset({0, 3, 4}))

        at_origin = recover(PLAN, QUANTITIES, (1,), "targeted", seed=13, latency=1)
        self.assertEqual(at_origin.withdrawn, frozenset({1, 2}))

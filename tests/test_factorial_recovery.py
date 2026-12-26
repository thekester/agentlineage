import unittest

from agentlineage.interventions import FACTORIAL_POLICIES, InterventionPolicy
from agentlineage.recovery import InspectionRecord, matched_inspections, recover
from agentlineage.scenarios import Event, Plan
from experiments.factorial_recovery import paired_effects


class FactorialRecoveryTests(unittest.TestCase):
    def test_paired_contrasts_use_both_levels_and_difference_of_differences(self):
        contrasts = paired_effects(1, 3, 4, 9)
        self.assertEqual(contrasts["continue_agent_main"], 4.5)
        self.assertEqual(contrasts["withdraw_descendants_main"], 3.5)
        self.assertEqual(contrasts["interaction"], 3)
        self.assertEqual(contrasts["targeted_minus_local"], 8)

    def test_agent_stop_and_descendant_withdrawal_are_independent(self):
        plan = Plan((Event(0, "author", "bad", 1, ()), Event(1, "reader", "derived", 1, (0,)),
                     Event(2, "author", "unrelated", 1, ()), Event(3, "reader", "later", 1, (1,))),
                    frozenset({"unrelated"}))
        quantities = (-1, -1, 10, -1)
        results = {name: recover(plan, quantities, (0,), policy, 13, latency=1)
                   for name, policy in FACTORIAL_POLICIES.items()}
        self.assertEqual(results["local"].active_steps, frozenset({1, 3}))
        self.assertEqual(results["local_with_descendants"].active_steps, frozenset())
        self.assertEqual(results["withdraw_only"].active_steps, frozenset({1, 2, 3}))
        self.assertEqual(results["targeted"].active_steps, frozenset({2}))
        self.assertEqual(results["local"], recover(plan, quantities, (0,), "local", 13, latency=1))
        self.assertEqual(results["targeted"], recover(plan, quantities, (0,), "targeted", 13, latency=1))
        self.assertEqual({result.inspections for result in results.values()}, {1})

    def test_descendants_can_be_withdrawn_without_retracting_the_alerted_version(self):
        plan = Plan((Event(0, "a", "bad", 1, ()), Event(1, "b", "derived", 1, (0,))), frozenset())
        journal = []
        outcome = recover(plan, (-1, -1), (0,), InterventionPolicy(False, True, False), 13, latency=1, journal=journal)
        self.assertEqual(outcome.withdrawn, frozenset({1}))
        self.assertEqual(outcome.active_steps, frozenset({0}))
        self.assertEqual(journal[-1].clock, 1)

    def test_matched_schedule_has_exact_cost_and_shared_delivery_time(self):
        slots, barrier = matched_inspections(40, 8, 2, "13/case-0000")
        self.assertEqual(len(set(slots)), 8)
        self.assertTrue(all(0 <= step < 20 for step in slots))
        self.assertEqual(barrier, 21)

    def test_journal_records_each_withdrawal_only_when_the_version_is_available(self):
        plan = Plan((Event(0, "a", "bad", 1, ()), Event(1, "b", "derived", 1, (0,))), frozenset())
        journal = []
        recover(plan, (-1, -1), (0, 1), "targeted", 13, intervene_at=1, journal=journal)
        alerts = [item for item in journal if isinstance(item, InspectionRecord)]
        self.assertEqual([item.withdrawn for item in alerts], [(0, 1), ()])

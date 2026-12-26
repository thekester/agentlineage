import unittest

from agentlineage.scenarios import Family, generate_scenarios


class ScenarioTests(unittest.TestCase):
    def test_seeded_suite_contains_five_distinct_fault_patterns(self):
        suite = generate_scenarios(per_family=1, seeds=(13,))
        self.assertEqual(suite, generate_scenarios(per_family=1, seeds=(13,)))
        by_family = {scenario.family: scenario for scenario in suite}
        self.assertEqual(set(by_family), set(Family))

        nominal = by_family[Family.NOMINAL]
        isolated = by_family[Family.ISOLATED]
        propagated = by_family[Family.PROPAGATED]
        independent = by_family[Family.INDEPENDENT]
        corrected = by_family[Family.CORRECTED]

        self.assertFalse(any(nominal.origins))
        self.assertEqual(len([origins for origins in isolated.origins if origins]), 1)
        self.assertGreaterEqual(sum(bool(roots) for roots in propagated.origins), 3)
        self.assertEqual(len(independent.faults), 2)
        self.assertEqual(len({independent.plan.events[i].agent for i in independent.faults}), 2)

        origin = corrected.faults[0]
        artifact = corrected.plan.events[origin].artifact
        replacements = [event for event in corrected.plan.events[origin + 1:] if event.artifact == artifact]
        self.assertTrue(replacements)
        self.assertFalse(corrected.origins[replacements[0].step])

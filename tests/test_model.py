import unittest

from agentlineage.model import rollout
from agentlineage.scenarios import Event, Family, Plan, Scenario


class ModelTests(unittest.TestCase):
    def test_format_failures_and_model_faults_have_separate_accounting(self):
        plan = Plan((Event(0, "intake", "a", 1, ()), Event(1, "review", "b", 1, (0,)),
                     Event(2, "dispatch", "c", 1, (1,))), frozenset({"c"}))
        scenario = Scenario("test", Family.NOMINAL, 13, plan, (7, 8, 9), (), (frozenset(),) * 3)
        choices = iter((None, "flag", "flag"))
        actual, quantities, decisions = rollout(scenario, lambda event, inputs: next(choices))
        self.assertEqual(quantities, (7, -1, -1))
        self.assertEqual(actual.faults, (1,))
        self.assertEqual(actual.origins, (frozenset(), frozenset({1}), frozenset({1})))
        self.assertEqual([decision.status for decision in decisions], ["format_error", "rule_error", "correct"])

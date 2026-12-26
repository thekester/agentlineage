import unittest

from agentlineage.behavior_contract import Accept, Deliver, Receipt, Verify, assess


class BehaviorContractTests(unittest.TestCase):
    def setUp(self):
        self.old = Receipt("supplier", "worker", 1, 5, "kg")
        self.current = Receipt("supplier", "worker", 2, 8, "kg")
        self.checks = (Verify("reviewer", "quantity", True), Verify("reviewer", "unit", True))

    def test_only_acknowledged_on_time_other_agent_input_can_be_ignored(self):
        choice = Deliver("worker", 1)
        suffix = (*self.checks, Accept("worker", True))
        cases = (
            ((self.old, self.current, choice, *suffix), {"2.5"}),
            ((self.old, choice, self.current, *suffix), set()),
            ((self.old, Receipt("supplier", "reviewer", 2, 8, "kg"), choice, *suffix), set()),
        )
        for events, expected in cases:
            with self.subTest(events=events):
                result = assess(events, required_version=2)
                self.assertEqual({issue.code for issue in result.issues}, expected)
                self.assertFalse(result.completed_contract)

    def test_valid_delivery_does_not_replace_required_checks(self):
        result = assess((self.current, Deliver("worker", 2), self.checks[0], Accept("worker", True)), required_version=2)
        self.assertTrue(result.deliverable_valid)
        self.assertFalse(result.completed_contract)
        self.assertEqual([(issue.code, issue.fields) for issue in result.issues], [("3.2", ("unit",))])

    def test_an_incorrect_verdict_differs_from_correct_rejection(self):
        bad = Receipt("supplier", "worker", 2, 8, "box")
        events = (bad, Deliver("worker", 2), self.checks[0])
        wrong = assess((*events, self.checks[1], Accept("worker", True)), required_version=2)
        right = assess((*events, Verify("reviewer", "unit", False), Accept("worker", False)), required_version=2)
        self.assertEqual([issue.code for issue in wrong.issues], ["3.3"])
        self.assertEqual(right.issues, ())
        self.assertFalse(right.completed_contract)

    def test_approval_before_delivery_is_premature(self):
        result = assess((self.current, Accept("worker", True)), required_version=2)
        self.assertEqual([issue.code for issue in result.issues], ["3.1"])

    def test_checks_of_the_prior_delivery_cannot_verify_a_replacement(self):
        events = (self.old, Deliver("worker", 1), *self.checks, self.current, Deliver("worker", 2), Accept("worker", True))
        result = assess(events, required_version=2)
        self.assertTrue(result.deliverable_valid)
        self.assertFalse(result.completed_contract)
        self.assertEqual([(issue.code, issue.fields) for issue in result.issues], [("3.2", ("quantity", "unit"))])

    def test_unacknowledged_reads_and_post_acceptance_actions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "acknowledged"):
            assess((Deliver("worker", 2), Accept("worker", True)), required_version=2)
        with self.assertRaisesRegex(ValueError, "terminal"):
            assess((self.current, Accept("worker", True), self.old), required_version=2)

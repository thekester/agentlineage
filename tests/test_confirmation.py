import unittest

from agentlineage.confirmation import complete_pairs


class ConfirmationInputTests(unittest.TestCase):
    def test_case_union_cannot_hide_a_missing_or_duplicate_pair(self):
        rows = [{"case": case, "policy": policy} for case in ("one", "two") for policy in ("local", "targeted")]
        self.assertTrue(complete_pairs(rows, "case", "targeted", "local", 2))
        self.assertFalse(complete_pairs(rows[:-1], "case", "targeted", "local", 2))
        self.assertFalse(complete_pairs(rows + rows[:1], "case", "targeted", "local", 2))

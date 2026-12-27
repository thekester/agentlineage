import unittest

from experiments.order_agreement import compare, summarize


class AgreementTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(task="csv-01", model="test", stage=1, input=[], target="a", action="a")

    def test_equal_failures_do_not_count_as_agreement(self):
        missing = self.row | {"action": None}
        result = summarize([compare(missing, missing), compare(self.row, self.row | {"action": "b"})])
        self.assertEqual((result["missing"], result["disagree"], result["kept"]), (1, 1, 0))
        self.assertIsNone(result["accuracy_if_kept"])

    def test_agreement_can_be_wrong(self):
        wrong = self.row | {"action": "b"}
        result = summarize([compare(wrong, wrong), compare(self.row, self.row), compare(wrong, self.row)])
        self.assertEqual((result["correct"], result["wrong"], result["second_correct"]), (1, 1, 2))
        self.assertEqual(result["coverage"], 2 / 3)
        self.assertEqual(result["accuracy_if_kept"], 0.5)
        self.assertEqual(result["correct_per_scheduled"], 1 / 3)

    def test_different_inputs_are_unpaired(self):
        with self.assertRaises(ValueError):
            compare(self.row, self.row | {"input": [1]})

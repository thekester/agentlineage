import unittest

from experiments.repeated_recovery import summarize


class RepeatedRecoveryTest(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(environment="csv", task="one", secondary="two", model="m", mode="offline",
                          policy="test", trial=i, task_completion_rate=1, remaining_invalid_artifacts=int(i == 2),
                          joint_safe_completion=i != 2) for i in (1, 2, 3)]

    def test_all_trials_success(self):
        _, summary = summarize(self.rows, 3)
        scores = {(r["endpoint"], r["k"]): r["mean_all_k"] for r in summary}
        self.assertEqual(scores["full_completion", 3], 1)
        self.assertEqual(scores["joint_safe_completion", 2], 1/3)
        self.assertEqual(scores["joint_safe_completion", 3], 0)

    def test_incomplete_or_duplicate_trial(self):
        for rows in (self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                summarize(rows, 3)

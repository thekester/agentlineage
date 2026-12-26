import unittest
from unittest.mock import patch

from agentlineage.model import StructuredAction
from agentlineage.workflow_tasks import SOFTWARE, build_tasks
from experiments.workflow_reliability import build_trial_design, evaluate_trial, summarize_trials


class WorkflowReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.task = build_tasks(SOFTWARE, 1)[0]
        self.datasets = ((SOFTWARE, (self.task,)),)
        self.design = build_trial_design(self.datasets, 3, 42)

    def test_pass_hat_counts_all_successes_in_a_sample_without_replacement(self):
        rows = [trial | {"model": "local", "workflow_pass": status} for trial, status in zip(self.design, (1, 0, 1))]
        tasks, summary = summarize_trials(rows, self.design, ("local",))
        self.assertEqual([row["pass_hat_k"] for row in tasks], [2 / 3, 1 / 3, 0])
        self.assertEqual([row["pass_hat_k"] for row in summary], [2 / 3, 1 / 3, 0])

    def test_rejects_missing_duplicate_or_changed_trials(self):
        rows = [trial | {"model": "local", "workflow_pass": 1} for trial in self.design]
        for invalid in (rows[:-1], rows + rows[:1], rows[:-1] + [rows[-1] | {"stage_one_seed": -1}],
                        rows[:-1] + [rows[-1] | {"workflow_pass": None}]):
            with self.subTest(rows=invalid), self.assertRaises(ValueError):
                summarize_trials(invalid, self.design, ("local",))

    def test_requires_equal_trial_counts_and_distinct_stage_seeds_in_the_design(self):
        other_task = self.design[0] | {"task": "other", "stage_one_seed": -1, "stage_two_seed": -2}
        with self.assertRaisesRegex(ValueError, "same planned number"):
            summarize_trials([], [*self.design, other_task], ("local",))
        duplicate_seed = self.design[-1] | {"stage_one_seed": self.design[0]["stage_one_seed"]}
        with self.assertRaisesRegex(ValueError, "stage seeds"):
            summarize_trials([], [*self.design[:-1], duplicate_seed], ("local",))

    def test_reset_fixture_and_distinct_stage_seeds(self):
        self.assertEqual(len({trial[key] for trial in self.design for key in ("stage_one_seed", "stage_two_seed")}), 6)
        self.assertEqual(self.design, build_trial_design(self.datasets, 3, 42))
        with patch("experiments.workflow_reliability.choose_structured_action_diagnostic") as choose:
            choose.side_effect = [StructuredAction(action, "accepted") for action in self.task.steps * 2]
            outcomes = [evaluate_trial("local", SOFTWARE, self.task, trial, .7) for trial in self.design[:2]]
        self.assertEqual([row["workflow_pass"] for row in outcomes], [1, 1])
        self.assertEqual(choose.call_args_list[0].args[1], choose.call_args_list[2].args[1])
        self.assertEqual([call.kwargs["seed"] for call in choose.call_args_list], [
            trial[key] for trial in self.design[:2] for key in ("stage_one_seed", "stage_two_seed")])
        self.assertEqual({call.kwargs["temperature"] for call in choose.call_args_list}, {.7})

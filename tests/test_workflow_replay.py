import unittest

from agentlineage.model import StructuredAction
from agentlineage.workflow_tasks import SOFTWARE, build_tasks
from experiments.workflow_pilot import _prompt
from experiments.workflow_replay import _evaluate_pair, evaluate_replay, freeze_inputs


class WorkflowReplayTests(unittest.TestCase):
    def test_second_request_uses_reference_even_if_stage_one_is_rejected(self):
        task = build_tasks(SOFTWARE, 1)[0]
        inputs = freeze_inputs(SOFTWARE, task)
        seen = []

        def choose(prompt, actions):
            seen.append((prompt, actions))
            return (StructuredAction(None, "malformed_response") if len(seen) == 1 else
                    StructuredAction(task.steps[1], "accepted"))

        rows = evaluate_replay(SOFTWARE, task, inputs, choose)
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[1][0], _prompt(SOFTWARE, task.steps[1], task.intermediate, 2))
        self.assertEqual([row["exact_output"] for row in rows], [False, True])
        self.assertTrue(all("workflow_pass" not in row for row in rows))

    def test_fixture_holds_prompts_and_allowed_actions_only(self):
        task = build_tasks(SOFTWARE, 1)[0]
        fixture = freeze_inputs(SOFTWARE, task)
        self.assertEqual(set(vars(fixture[0])), {"environment", "task", "stage", "prompt", "actions"})
        self.assertEqual(fixture[0].actions, tuple(SOFTWARE.operations))
        self.assertEqual(fixture, freeze_inputs(SOFTWARE, task))

    def test_rollout_rescoring_does_not_replace_a_decision_on_the_frozen_input(self):
        task = build_tasks(SOFTWARE, 1)[0]
        fixture = freeze_inputs(SOFTWARE, task)

        def choose(prompt, actions):
            if prompt == fixture[0].prompt:
                return StructuredAction("invert", "accepted")
            return StructuredAction(task.steps[1] if prompt == fixture[1].prompt else "scale", "accepted")

        paired, _, replay, rollout = _evaluate_pair("local", SOFTWARE, task, fixture, choose, replay_first=False)
        self.assertFalse(paired["stage_two_prompt_matches"])
        self.assertTrue(replay[1]["action_match"])
        self.assertEqual(rollout["stage_two_on_reference_pass"], 0)
        self.assertEqual(rollout["workflow_pass"], 0)

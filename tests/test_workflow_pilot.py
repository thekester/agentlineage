import unittest
from dataclasses import replace

from agentlineage.model import StructuredAction
from agentlineage.workflow_tasks import SOFTWARE, CSV, Operation, Task, build_tasks, execute_task
from experiments.workflow_pilot import _evaluate


class WorkflowPilotTests(unittest.TestCase):
    def test_reference_labels_do_not_change_when_the_runtime_implementation_is_wrong(self):
        expected = build_tasks(SOFTWARE, 1)[0]
        first, second = expected.steps
        faulty = replace(SOFTWARE, operations=SOFTWARE.operations | {first: Operation("Fault injection", lambda values: values)})
        rebuilt = build_tasks(faulty, 1)[0]
        self.assertEqual(rebuilt, expected)
        responses = iter((StructuredAction(first, "accepted"), StructuredAction(second, "accepted")))
        result = _evaluate(faulty, rebuilt, lambda prompt, actions: next(responses))
        self.assertEqual(result["correct_actions"], 2)
        self.assertEqual((result["stage_one_pass"], result["workflow_pass"]), (0, 0))

    def test_missing_first_output_blocks_stage_two_and_preserves_task_failure(self):
        task = build_tasks(SOFTWARE)[0]
        responses = iter((StructuredAction(None, "unsupported_action"),))
        outcome = _evaluate(SOFTWARE, task, lambda prompt, actions: next(responses))
        self.assertEqual(outcome["model_requests"], 1)
        self.assertEqual(outcome["second_status"], "blocked_by_previous_stage")
        self.assertIsNone(outcome["stage_two_on_reference_pass"])
        self.assertEqual((outcome["unsupported_actions"], outcome["format_errors"], outcome["workflow_pass"]), (1, 0, 0))

    def test_valid_but_wrong_operation_does_not_count_as_format_failure(self):
        task = build_tasks(SOFTWARE)[0]
        responses = iter(StructuredAction(action, "accepted") for action in task.steps[::-1])
        outcome = _evaluate(SOFTWARE, task, lambda prompt, actions: next(responses))
        self.assertEqual((outcome["model_requests"], outcome["format_errors"], outcome["workflow_pass"]), (2, 0, 0))
        self.assertEqual(outcome["workflow_status"], "wrong_final_state")

    def test_each_environment_has_fifty_unique_order_sensitive_two_stage_tasks(self):
        for environment in (SOFTWARE, CSV):
            tasks = build_tasks(environment)
            self.assertEqual(len(tasks), 50)
            self.assertEqual(len({task.steps for task in tasks}), 50)
            for task in tasks:
                correct = execute_task(environment, task, task.steps)
                self.assertEqual(correct, task.expected)
                self.assertNotEqual(execute_task(environment, task, task.steps[::-1]), task.expected)

    def test_unknown_actions_cannot_be_executed(self):
        task = build_tasks(SOFTWARE)[0]
        with self.assertRaises(KeyError):
            execute_task(SOFTWARE, task, ("unknown_action", task.steps[1]))

    def test_normalizing_before_deduplication_preserves_only_the_first_customer_row(self):
        rows = ((" b ", "paid", 1, 100), ("B", "paid", 2, 200), ("a", "paid", 3, 300))
        expected = (("B", "paid", 1, 100), ("A", "paid", 3, 300))
        task = Task("example", ("normalize_code", "unique_code"), rows, (), expected)
        self.assertEqual(execute_task(CSV, task, task.steps), expected)
        self.assertEqual(len(execute_task(CSV, task, task.steps[::-1])), 3)

    def test_reference_preserves_exact_values_and_stable_order_on_boundary_inputs(self):
        self.assertEqual(SOFTWARE.reference("halves", (-3, -1, 0, 3)), (-2, -1, 0, 1))
        rows = (("B", "paid", 3, 10**30), ("A", "refund", 3, -10), ("B", "paid", -1, 10**30))
        self.assertEqual(CSV.reference("sort_cents", rows), (rows[0], rows[2], rows[1]))
        self.assertEqual(CSV.reference("unique_code", rows), rows[:2])
        self.assertEqual(CSV.reference("discount", rows)[1][-1], 0)
        self.assertEqual(CSV.reference("reset_refund_units", rows)[1][2], 0)
        self.assertTrue(all(CSV.reference(operation, ()) == () for operation in CSV.operations))

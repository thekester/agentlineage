from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agentlineage.artifacts import write_csv, write_json, write_jsonl
from agentlineage.interventions import FACTORIAL_POLICIES
from agentlineage.model import StructuredAction
from agentlineage.workflow_recovery import execute, plan
from agentlineage.workflow_tasks import SOFTWARE, CSV, build_tasks
from experiments.model_recovery import MODELS, run, schedule, summarize
from experiments.model_recovery_audit import compare, verify


def correct(number, author, target, inputs, available):
    return StructuredAction(target, "accepted")


def wrong_first(number, author, target, inputs, available):
    return StructuredAction("offset" if number == 1 else target, "accepted")


class ModelRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.steps = plan(SOFTWARE, *build_tasks(SOFTWARE, 2))

    def test_reference_verifies_all_five_publications_independently(self):
        for env in (SOFTWARE, CSV):
            steps = plan(env, *build_tasks(env, 2))
            journal, scores = execute(env, steps, correct)
            self.assertTrue(scores["joint_safe_completion"])
            self.assertEqual(scores["new_requests"], 5)
            self.assertFalse(scores["alert"])
            self.assertTrue(all(event["exact_state"] for event in journal))
        op = self.steps[0].target
        broken = replace(SOFTWARE, operations=SOFTWARE.operations | {op: SOFTWARE.operations["offset"]})
        self.assertTrue(execute(broken, self.steps, correct)[1]["alert"])

    def test_factorial_switches_control_different_branches(self):
        trace, _ = execute(SOFTWARE, self.steps, wrong_first)
        expected = {"local": [2, 5], "local_with_descendants": [], "withdraw_only": [2, 3, 4, 5],
                    "targeted": [3, 4]}
        for name, policy in FACTORIAL_POLICIES.items():
            events, scores = execute(SOFTWARE, self.steps, policy=policy, trace=trace)
            self.assertEqual([e["step"] for e in events if e["active"]], expected[name])
            self.assertEqual(scores["new_requests"], 0)
            self.assertTrue(scores["alert"])
            self.assertEqual(scores["inspections"], 1)
        self.assertTrue(all(e["active"] for e in trace))

    def test_interactive_suffix_only_sees_available_publications(self):
        trace, _ = execute(SOFTWARE, self.steps, wrong_first)
        calls = []

        def observe(number, author, target, inputs, available):
            calls.append((number, available))
            return StructuredAction("scale", "accepted")

        events, scores = execute(SOFTWARE, self.steps, observe, policy=FACTORIAL_POLICIES["targeted"], trace=trace)
        self.assertEqual(calls, [(3, []), (4, [3])])
        self.assertEqual(events[3]["input"], events[2]["output"])
        self.assertEqual(scores["new_requests"], 2)
        self.assertEqual(events[4]["status"], "input_unavailable")

    def test_absence_is_not_an_inspection_or_alert(self):
        def reject(*_):
            return StructuredAction(None, "generation_limit")
        trace, scores = execute(SOFTWARE, self.steps, reject)
        self.assertEqual(scores["new_requests"], 2)
        self.assertEqual(scores["inspections"], 0)
        self.assertIsNone(scores["alert"])
        self.assertEqual(scores["task_completion_rate"], 0)
        self.assertFalse(scores["joint_safe_completion"])
        with self.assertRaises(ValueError):
            execute(SOFTWARE, self.steps, policy=FACTORIAL_POLICIES["local"], trace=trace[:-1])

    def test_seed_schedule_and_disk_replay(self):
        panel = list(schedule(2, 3))
        seeds = [s for *_, scheduled in panel for s in scheduled]
        self.assertEqual(len(set(seeds)), 60)
        journals, outcomes = run(panel, MODELS, 1, lambda *_: correct)
        self.assertEqual(len(outcomes), 24 * 5 + 12 * 4)
        self.assertEqual(len(compare(journals, outcomes)), 24 * 6 + 12 * 10)
        with TemporaryDirectory() as directory:
            out = Path(directory)
            write_json(out / "metadata.json", {"tasks_per_environment": 2, "trials": 3,
                       "interactive_tasks_per_environment": 1, "models": [{"name": m} for m in MODELS],
                       "actual_model_requests": sum(r["new_requests"] for r in outcomes)})
            write_jsonl(out / "schedule.jsonl", (key | {"steps": list(map(asdict, steps)), "seeds": seeds}
                                                 for _, _, key, steps, seeds in panel))
            write_jsonl(out / "journals.jsonl", journals)
            write_csv(out / "outcomes.csv", outcomes)
            write_csv(out / "summary.csv", summarize(outcomes))
            self.assertEqual(verify(out)[1], outcomes)
            journals[-1]["events"][0]["active"] = False
            write_jsonl(out / "journals.jsonl", journals)
            with self.assertRaisesRegex(ValueError, "journal"):
                verify(out)

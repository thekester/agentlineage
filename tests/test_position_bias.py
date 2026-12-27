from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from agentlineage.artifacts import write_jsonl
from agentlineage.model import StructuredAction
from agentlineage.workflow_tasks import CSV, build_tasks
from experiments.position_analysis import archived, contrast, metrics, verified_panel
from experiments.position_bias import ARMS, CATALOG, design, evaluate, first_displayed, main
from experiments.workflow_pilot import MODELS, _prompt


class PositionTests(unittest.TestCase):
    def setUp(self):
        self.tasks = build_tasks(CSV)
        self.schedule = design(self.tasks)

    def test_balanced_independent_permutations_and_matched_names(self):
        self.assertEqual(self.schedule, design(self.tasks))
        for stage in (1, 2):
            for attr in ("prompt_order", "enum_order"):
                slots = Counter(getattr(self.schedule[t.id, stage, "G"], attr).index(t.steps[stage-1])
                                for t in self.tasks)
                self.assertEqual(len(slots), 17)
                self.assertEqual(set(slots.values()), {2, 3})
        task = self.tasks[0]
        a, b, c, d, e, f, g, h = [self.schedule[task.id, 1, arm] for arm in ARMS]
        self.assertEqual(a.request(task.steps[0], task.inputs, 1),
                         (_prompt(CSV, task.steps[0], task.inputs, 1), CATALOG))
        self.assertEqual((b.prompt_order, b.enum_order), (CATALOG[::-1], CATALOG))
        self.assertEqual((c.prompt_order, c.enum_order), (CATALOG, CATALOG[::-1]))
        self.assertEqual((d.prompt_order, d.enum_order), (CATALOG[::-1], CATALOG[::-1]))
        self.assertEqual((g.prompt_order, g.enum_order), (e.prompt_order, f.enum_order))
        self.assertNotEqual(g.prompt_order, g.enum_order)
        self.assertEqual((g.prompt_order, g.enum_order), (h.prompt_order, h.enum_order))
        self.assertTrue(set(h.labels.values()).isdisjoint(CATALOG))

    def test_opaque_decoding_and_first_displayed_control(self):
        t = self.tasks[0]
        for arm in ARMS:
            rows = evaluate(t, self.schedule, arm, "interactive", "first_displayed", first_displayed)
            self.assertEqual(metrics(rows)["prompt_first_rate"], 1)
            self.assertEqual(metrics(rows)["requests"], 0)
            for row in rows:
                self.assertEqual(row["action"], self.schedule[t.id, row["stage"], arm].prompt_order[0])

    def test_failed_first_choice_only_blocks_interactive_request(self):
        def reject(*_):
            return StructuredAction(None, "malformed_response")
        t = self.tasks[0]
        isolated, live = [evaluate(t, self.schedule, "A", mode, "test", reject)
                          for mode in ("isolated", "interactive")]
        self.assertEqual(isolated[1]["input"], t.intermediate)
        self.assertIsNone(live[1]["input"])
        self.assertEqual(metrics(isolated)["requests"], 2)
        self.assertEqual(metrics(live)["requests"], 1)
        self.assertIsNone(metrics(live)["entropy_bits"])
        self.assertEqual(metrics(live)["action_accuracy"], 0)

    def test_reference_input_does_not_depend_on_first_choice(self):
        t = self.tasks[0]
        isolated, live = [evaluate(t, self.schedule, "A", mode, "first_displayed", first_displayed)
                          for mode in ("isolated", "interactive")]
        self.assertEqual(live[1]["input"], live[0]["output"])
        self.assertEqual(isolated[1]["input"], t.intermediate)
        self.assertNotEqual(isolated[1]["input"], live[1]["input"])

    def test_paired_contrasts_and_archive_counts(self):
        rows = list(archived(Path("results/workflow-pilot")))
        model, baseline = [{(r["task"], r["stage"]): r for r in rows if r["model"] == label}
                           for label in (MODELS[0], "first_displayed")]
        self.assertEqual(Counter(r["action"] for r in model.values()), {"normalize_code": 93, "drop_first": 7})
        self.assertEqual(sum(r["target"] == "normalize_code" for r in model.values()), 3)
        pair = contrast("interactive", baseline, model)
        self.assertEqual(pair["changed"], 7)
        self.assertAlmostEqual(pair["action_accuracy_delta"], .07)
        self.assertEqual(pair["success_delta"], 0)
        with self.assertRaises(ValueError):
            contrast("interactive", {}, model)

    def test_baseline_panel_rejects_changed_position_and_missing_decision(self):
        with TemporaryDirectory() as directory:
            out = Path(directory) / "panel"
            args = ["position_bias", "--baseline-only", "--tasks", "2", "--output", str(out)]
            with patch("sys.argv", args), patch("builtins.print"):
                main()
            rows = verified_panel(out)
            self.assertEqual(len(rows), 64)
            self.assertTrue(all(r["model_requests"] == 0 for r in rows))
            for bad in (rows[:-1], [rows[0] | {"prompt_position": 2}] + rows[1:]):
                write_jsonl(out / "decisions.jsonl", bad)
                with self.assertRaises(ValueError):
                    verified_panel(out)

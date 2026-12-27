from pathlib import Path
import unittest

from experiments.position_analysis import verified_panel
from experiments.position_diagnostics import classify, diagnostics
from experiments.workflow_pilot import MODELS


class PositionDiagnosticsTests(unittest.TestCase):
    def test_stationary_selection_cannot_distinguish_order_from_identity(self):
        old = ("a", "b", "c")
        orders = old, old[::-1]
        a, b, c, missing = ({"action": v} for v in (*old, None))
        self.assertEqual(classify(b, b, orders), "stationary")
        self.assertEqual(classify(b, a, orders), "stationary")
        self.assertEqual(classify(a, a, orders), "kept_action")
        self.assertEqual(classify(a, c, orders), "kept_slot")
        self.assertEqual(classify(a, b, orders), "neither")
        self.assertEqual(classify(a, missing, orders), "unpaired")
        self.assertEqual(classify(a, a, None), "same")

    def test_panel_repeats_and_positions(self):
        rows = verified_panel(Path("results/position-panel"))
        comparisons, repeats, positions = diagnostics(rows)
        reversal = {r["model"]: r for r in comparisons if (r["reference"], r["treatment"]) == ("A", "B")}
        self.assertEqual(reversal["first_displayed"]["kept_slot"], 8)
        self.assertEqual(reversal[MODELS[0]]["kept_slot"], 3)
        self.assertEqual(reversal[MODELS[0]]["neither"], 5)
        self.assertEqual(reversal[MODELS[1]]["kept_action"], 5)
        for model in MODELS:
            cases = [r for r in repeats if r["model"] == model]
            self.assertEqual(sum(r["accepted_pairs"] for r in cases), 32)
            self.assertEqual(sum(r["changed"] for r in cases), 0)
            slots = [r for r in positions if r["model"] == model and r["order"] == "prompt" and r["arm"] == "A"]
            self.assertEqual(len(slots), 17)
            self.assertEqual(sum(r["scheduled"] for r in slots), 8)
            self.assertTrue(all(r["accuracy"] is None for r in slots if not r["scheduled"]))

    def test_changed_input_invalidates_repeat(self):
        rows = verified_panel(Path("results/position-panel"))
        rows[0]["input"] = []
        with self.assertRaisesRegex(ValueError, "requests differ"):
            diagnostics(rows)

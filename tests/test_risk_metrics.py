import csv
import unittest

from agentlineage import risk_metrics as risk
from agentlineage.cluster_intervals import PairedCase, clustered_interval
from experiments import residual_risk as study


class RiskTests(unittest.TestCase):
    def test_inclusive_curve_and_joint_endpoint(self):
        counts = [0, 0, 2, 5]
        self.assertEqual(risk.probability_any_invalid(counts), .5)
        self.assertEqual(risk.probability_severe_failure(counts), .25)
        self.assertEqual(dict(risk.exceedance_curve(counts)), {1: .5, 2: .5, 3: .25, 4: .25, 5: .25, 6: 0})
        self.assertEqual(risk.joint_safe_completion(counts, [1, .9, 1, 0]), .25)

    def test_discrete_quantile_and_fractional_ties(self):
        self.assertEqual(risk.p95_invalid_artifacts(range(100)), 94)
        self.assertEqual(risk.p99_invalid_artifacts(range(100)), 98)
        self.assertEqual(risk.cvar_95([1] * 26 + [3, 3, 3, 9]), 7)
        self.assertEqual(risk.cvar_95([0, 7]), 7)
        self.assertEqual(risk.cvar_95(range(100)), 97)

    def test_regret_dominance_and_tied_frontier(self):
        self.assertEqual(risk.worst_case_regret([3, 10], [4, 3]), 7)
        self.assertEqual(risk.worst_case_regret([0], [1]), 0)
        self.assertEqual(risk.dominance(1, .2), "tradeoff")
        self.assertEqual(risk.dominance(0, .2), "dominates")
        points = {"a": (.5, .2), "b": (.5, .2), "c": (.5, .3), "d": (.8, .4)}
        self.assertEqual(risk.pareto_front(points), {"a", "b", "d"})

    def test_invalid_inputs(self):
        for counts in ([], [-1], [1.5], [True]):
            with self.assertRaises(ValueError):
                risk.cvar_95(counts)
        with self.assertRaises(ValueError):
            risk.worst_case_regret([0], [0, 1])
        with self.assertRaises(ValueError):
            risk.joint_safe_completion([0], [float("nan")])

    def test_published_cohort_and_fail_closed_pairing(self):
        with study.SOURCE.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        cases = study.read_cases(rows)
        self.assertEqual(len(cases), 1500)
        endpoint = study.endpoints(cases, "targeted")
        self.assertEqual(sum(endpoint["probability_any_invalid"]), 773)
        self.assertEqual(sum(endpoint["probability_severe_failure"]), 115)
        self.assertEqual(sum(endpoint["joint_safe_completion"]), 637)
        paired = tuple(PairedCase(s, f, cells["targeted"][0] - cells["withdraw_only"][0])
                       for s, f, cells in cases.values())
        bounds = clustered_interval(paired, "seed", study.REPLICATES)
        self.assertEqual((bounds["clusters"], bounds["ci_high"]), (30, -.5))
        pairs, losses = study.comparisons(cases)
        targeted = next(p for p in pairs if p["policy"] == "targeted" and p["reference"] == "local")
        self.assertEqual((targeted["fewer_invalid"], targeted["equal_invalid"], targeted["more_invalid"]),
                         (237, 1218, 45))
        self.assertEqual(targeted["worst_case_regret"], 7)
        self.assertTrue(any(row["case"] == "case-1028" and row["extra_invalid"] == 7 for row in losses))
        for bad in (rows[:-1], rows + rows[:1], *([rows[0] | change] + rows[1:] for change in (
                {"inspections": "7"}, {"seed": "0"}, {"task_completion_rate": "nan"},
                {"family": "nominal"}, {"remaining_invalid_artifacts": "-1"}))):
            with self.assertRaises(ValueError):
                study.read_cases(bad)

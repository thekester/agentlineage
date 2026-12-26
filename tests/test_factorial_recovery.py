import unittest

from agentlineage.interventions import FACTORIAL_POLICIES, InterventionPolicy
from agentlineage.recovery import InspectionRecord, matched_inspections, recover
from agentlineage.scenarios import Event, Plan, generate_scenarios
from experiments.factorial_recovery import _degradations, _scenario_replay, _summaries, paired_effects


class FactorialRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"case": "test", "family": "isolated", "seed": 13, "has_fault": True, "policy": policy,
             "inspections": 8, "valid_work_lost": value, "remaining_invalid_artifacts": 1,
             "task_completion_rate": value / 4, "recovery_success": 0}
            for value, policy in enumerate(FACTORIAL_POLICIES)
        ]

    def test_summary_aligns_arms_by_name_and_reports_adjusted_bounds(self):
        expected = _summaries(self.rows, 100)
        self.assertEqual(expected, _summaries(list(reversed(self.rows)), 100))
        effects, _, directions = expected
        interval = next(row for row in effects if row["metric"] == "task_completion_rate"
                        and row["contrast"] == "continue_agent_main")
        self.assertEqual(interval["estimate"], .5)
        self.assertEqual(interval["adjusted_ci_low"], .5)
        comparison = next(row for row in directions if row["metric"] == "valid_work_lost"
                          and row["baseline"] == "local" and row["candidate"] == "targeted")
        self.assertEqual((comparison["wins"], comparison["ties"], comparison["losses"]), (0, 0, 1))

    def test_missing_and_nonfinite_primary_values_raise(self):
        for value in (None, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "task_completion_rate"):
                _summaries([*self.rows[:3], self.rows[3] | {"task_completion_rate": value}], 10)
        with self.assertRaisesRegex(ValueError, "task_completion_rate"):
            del self.rows[3]["task_completion_rate"]
            _summaries(self.rows, 10)

    def test_nominal_recovery_success_is_explicitly_inapplicable(self):
        rows = [row | {"family": "nominal", "has_fault": False, "recovery_success": None}
                for row in self.rows]
        nominal = [row for row in _summaries(rows, 10)[0] if row["metric"] == "recovery_success"]
        self.assertTrue(nominal)
        self.assertTrue(all(row["n"] == 0 and row["ineligible"] == 1 for row in nominal))
        with self.assertRaisesRegex(ValueError, "recovery_success"):
            _summaries(self.rows[:3] + [self.rows[3] | {"recovery_success": None}], 10)

    def test_rejects_mismatched_families_and_incomplete_or_duplicate_arms(self):
        with self.assertRaisesRegex(ValueError, "family"):
            _summaries(self.rows[:3] + [self.rows[3] | {"family": "propagated"}], 10)
        with self.assertRaisesRegex(ValueError, "missing.*targeted"):
            _summaries(self.rows[:3], 10)
        with self.assertRaisesRegex(ValueError, "duplicate.*local"):
            _summaries(self.rows + self.rows[:1], 10)

    def test_factorial_equivalence_and_shared_observations_on_small_cohort(self):
        for case in generate_scenarios(per_family=2, seeds=(13, 29)):
            rows, trace = _scenario_replay(case)
            self.assertEqual({row["inspections"] for row in rows}, {8})
            if trace:
                self.assertEqual(len(trace["observations"]), 8)
                self.assertEqual(set(trace["runs"]), set(FACTORIAL_POLICIES))
                self.assertTrue(trace["degradations"])

    def test_trace_selection_includes_degraded_valid_work_even_when_residual_is_unchanged(self):
        cells = {row["policy"]: row for row in self.rows}
        losses = _degradations(cells)
        self.assertEqual(len(losses), 6)
        self.assertEqual({loss["metric"] for loss in losses}, {"valid_work_lost"})
        self.assertIn({"baseline": "local", "candidate": "targeted", "metric": "valid_work_lost",
                       "baseline_value": 0, "candidate_value": 3, "difference": 3}, losses)

    def test_paired_contrasts_use_both_levels_and_difference_of_differences(self):
        contrasts = paired_effects(1, 3, 4, 9)
        self.assertEqual(contrasts["continue_agent_main"], 4.5)
        self.assertEqual(contrasts["withdraw_descendants_main"], 3.5)
        self.assertEqual(contrasts["interaction"], 3)
        self.assertEqual(contrasts["targeted_minus_local"], 8)

    def test_agent_stop_and_descendant_withdrawal_are_independent(self):
        plan = Plan((Event(0, "author", "bad", 1, ()), Event(1, "reader", "derived", 1, (0,)),
                     Event(2, "author", "unrelated", 1, ()), Event(3, "reader", "later", 1, (1,))),
                    frozenset({"unrelated"}))
        quantities = (-1, -1, 10, -1)
        results = {name: recover(plan, quantities, (0,), policy, 13, latency=1)
                   for name, policy in FACTORIAL_POLICIES.items()}
        self.assertEqual(results["local"].active_steps, frozenset({1, 3}))
        self.assertEqual(results["local_with_descendants"].active_steps, frozenset())
        self.assertEqual(results["withdraw_only"].active_steps, frozenset({1, 2, 3}))
        self.assertEqual(results["targeted"].active_steps, frozenset({2}))
        self.assertEqual(results["local"], recover(plan, quantities, (0,), "local", 13, latency=1))
        self.assertEqual(results["targeted"], recover(plan, quantities, (0,), "targeted", 13, latency=1))
        self.assertEqual({result.inspections for result in results.values()}, {1})

    def test_descendants_can_be_withdrawn_without_retracting_the_alerted_version(self):
        plan = Plan((Event(0, "a", "bad", 1, ()), Event(1, "b", "derived", 1, (0,))), frozenset())
        journal = []
        outcome = recover(plan, (-1, -1), (0,), InterventionPolicy(False, True, False), 13, latency=1, journal=journal)
        self.assertEqual(outcome.withdrawn, frozenset({1}))
        self.assertEqual(outcome.active_steps, frozenset({0}))
        self.assertEqual(journal[-1].clock, 1)

    def test_matched_schedule_has_exact_cost_and_shared_delivery_time(self):
        slots, barrier = matched_inspections(40, 8, 2, "13/case-0000")
        self.assertEqual(len(set(slots)), 8)
        self.assertTrue(all(0 <= step < 20 for step in slots))
        self.assertEqual(barrier, 21)

    def test_journal_records_each_withdrawal_only_when_the_version_is_available(self):
        plan = Plan((Event(0, "a", "bad", 1, ()), Event(1, "b", "derived", 1, (0,))), frozenset())
        journal = []
        recover(plan, (-1, -1), (0, 1), "targeted", 13, intervene_at=1, journal=journal)
        alerts = [item for item in journal if isinstance(item, InspectionRecord)]
        self.assertEqual([item.withdrawn for item in alerts], [(0, 1), ()])

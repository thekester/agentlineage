import unittest
from unittest.mock import patch

from agentlineage.attribution_baselines import AttributionContext, RANKERS, rank_origins, ranking_scores
from agentlineage.monitoring import Observation
from agentlineage.scenarios import Event, Family, Plan, Scenario
from experiments.attribution_baselines import _case_rows, _summary


class AttributionBaselineTests(unittest.TestCase):
    def test_all_rankers_receive_the_same_prefix_without_labels_or_future_validation(self):
        plans = (Event(0, "a", "root", 1, ()), Event(1, "b", "child", 1, (0,)), Event(2, "c", "later", 1, ()))
        case = Scenario("two-faults", Family.INDEPENDENT, 13, Plan(plans, frozenset()), (1, 1, 1),
                        (0, 2), (frozenset({0}), frozenset({0}), frozenset({2})))
        observations = (Observation(1, True), Observation(2, False))
        with patch("experiments.attribution_baselines.inspect", return_value=observations), \
             patch("experiments.attribution_baselines.rank_origins", wraps=rank_origins) as ranks:
            alerts, scenarios, origins = _case_rows(case, 1)
        self.assertEqual(len(ranks.call_args_list), len(RANKERS))
        context = ranks.call_args_list[0].args[0]
        self.assertTrue(all(call.args[0] is context for call in ranks.call_args_list))
        self.assertEqual(context, AttributionContext(((), (0,)), observations[:1]))
        self.assertEqual(set(vars(context)), {"parents", "observations"})
        missed = next(row for row in origins if row["policy"] == "earliest_ancestor" and row["origin_step"] == 2)
        self.assertEqual((missed["detected"], missed["correct_top1"], missed["correct_top3"]), (False, False, False))
        end_to_end = next(row for row in _summary(alerts, scenarios)[1]
                             if row["family"] == "all" and row["policy"] == "earliest_ancestor")
        self.assertEqual((end_to_end["injected_origins"], end_to_end["undetected_origins"],
                          end_to_end["origin_end_to_end_rate"]), (2, 1, .5))

    def test_context_rejects_future_edges_and_future_validation(self):
        with self.assertRaisesRegex(ValueError, "parent"):
            AttributionContext(((1,),), ())
        with self.assertRaisesRegex(ValueError, "observation"):
            AttributionContext(((),), (Observation(1, False),))

    def test_faulty_scenario_with_no_emitted_alert_remains_in_all_denominators(self):
        plan = Plan((Event(0, "a", "root", 1, ()),), frozenset())
        case = Scenario("not-detected", Family.ISOLATED, 13, plan, (1,), (0,), (frozenset({0}),))
        with patch("experiments.attribution_baselines.inspect", return_value=()):
            alerts, scenarios, origins = _case_rows(case, 1)
        self.assertEqual(alerts, [])
        self.assertTrue(all(not row["detected"] and not row["correct_top1"] for row in origins))
        for row in _summary(alerts, scenarios)[1]:
            self.assertEqual(row["scenarios_without_true_alert"], 1)
            self.assertEqual(row["origin_end_to_end_rate"], 0)
            self.assertEqual(row["any_origin_scenario_rate"], 0)
            self.assertEqual(row["all_origins_scenario_rate"], 0)

    def test_graph_candidates_are_visible_ancestors_and_the_alerted_version(self):
        context = AttributionContext(((), (0,), (), (1,)), ())
        self.assertEqual(rank_origins(context, "earliest_ancestor", 13), (0, 1, 3))
        self.assertEqual(rank_origins(context, "latest_ancestor", 13), (1, 0, 3))
        self.assertEqual(set(rank_origins(context, "highest_centrality", 13)), {0, 1, 3})
        self.assertEqual(rank_origins(context, "time_only", 13, age=1)[0], 2)

    def test_multi_origin_top_k_and_distance_score_the_nearest_true_origin(self):
        context = AttributionContext(((), (0,), (), (1, 2)), ())
        result = ranking_scores(context, (1, 2, 0), frozenset({0, 2}))
        self.assertEqual(result["top1"], 0)
        self.assertEqual(result["top3"], 1)
        self.assertEqual(result["reciprocal_rank"], .5)
        self.assertEqual(result["origin_distance"], 1)

    def test_unrelated_prediction_has_undefined_distance_and_counts_as_incorrect(self):
        context = AttributionContext(((), (0,), (), (1,)), ())
        result = ranking_scores(context, (2,), frozenset({0}))
        self.assertIsNone(result["origin_distance"])
        self.assertEqual(result["top1"], 0)
        self.assertEqual(result["reciprocal_rank"], 0)

import unittest

from agentlineage.benchmark import attribution_trials, score_attribution
from agentlineage.monitoring import Observation, attribute, inspect
from agentlineage.scenarios import Event, Plan


class AttributionAuditTests(unittest.TestCase):
    def test_oracle_counts_the_current_root_but_cannot_see_a_future_inspection(self):
        observations = (Observation(1, True), Observation(2, True), Observation(4, True))
        origins = tuple(frozenset(roots) for roots in [(), (0,), (2,), (), (0, 2)])
        trials = attribution_trials(origins, observations)
        self.assertEqual([sorted(trial.visible_origins) for trial in trials], [[], [2], [2]])
        self.assertEqual([trial.inspected_before for trial in trials], [False, False, True])
        self.assertEqual([trial.origin_count for trial in trials], [1, 1, 2])
        scores = score_attribution(trials, {2: 2, 4: 2})
        self.assertEqual(scores["first_alert_accuracy"], 0)
        self.assertEqual(scores["subsequent_alert_accuracy"], 1)
        self.assertEqual(scores["attribution_coverage"], 2 / 3)
        self.assertEqual(scores["prior_origin_observed_rate"], 1 / 3)
        self.assertEqual(scores["attribution_given_unobserved_origin"], 0)
        self.assertEqual(scores["attribution_given_observed_origin"], 1)

    def test_multi_origin_merge_can_fall_short_of_the_visible_origin_ceiling(self):
        plan = Plan((Event(0, "intake", "a", 1, ()), Event(1, "review", "forwarded", 1, (0,)),
                     Event(2, "dispatch", "b", 1, ()), Event(3, "assembly", "merged", 1, (1, 2))),
                    frozenset({"merged"}))
        origins = tuple(frozenset(roots) for roots in [(0,), (0,), (2,), (0, 2)])
        observations = inspect((-1, -1, -1, -2), (1, 2, 3), 13)
        predictions = attribute(plan, observations, "validated", 13)
        trials = attribution_trials(origins, observations)
        self.assertEqual(predictions[3], 1)
        self.assertEqual(trials[-1].visible_origins, frozenset({2}))
        self.assertNotIn(predictions[3], trials[-1].origins)

    def test_missing_validation_leaves_the_path_open_but_a_clean_result_prunes_it(self):
        plan = Plan((Event(0, "intake", "a", 1, ()), Event(1, "review", "forwarded", 1, (0,)),
                     Event(2, "assembly", "merged", 1, (1,))), frozenset({"merged"}))
        missing = (Observation(0, True), Observation(2, True))
        observed_clean = (Observation(0, True), Observation(1, False), Observation(2, True))
        self.assertEqual(attribute(plan, missing, "validated", 13)[2], 0)
        self.assertEqual(attribute(plan, observed_clean, "validated", 13)[2], 2)

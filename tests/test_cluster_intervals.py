import unittest

from agentlineage.cluster_intervals import PairedCase, clustered_interval


class ClusterIntervalTests(unittest.TestCase):
    def test_seed_draw_keeps_all_paired_cases_in_a_seed(self):
        cases = (PairedCase(1, "a", 0), PairedCase(1, "b", 0),
                 PairedCase(2, "a", 10), PairedCase(2, "b", 10))
        interval = clustered_interval(cases, "seed", 200)
        self.assertEqual(interval, {"n": 4, "clusters": 2, "estimate": 5.0, "ci_low": 0.0, "ci_high": 10.0})

    def test_family_draw_reports_effective_blocks_and_the_scenario_weighted_estimate(self):
        cases = (PairedCase(1, "a", 0), PairedCase(2, "a", 0), PairedCase(2, "b", 9))
        interval = clustered_interval(cases, "family", 200)
        self.assertEqual(interval["estimate"], 3)
        self.assertEqual(interval["clusters"], 2)
        self.assertEqual((interval["ci_low"], interval["ci_high"]), (0, 9))

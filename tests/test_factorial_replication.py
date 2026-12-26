import unittest
from unittest.mock import patch

from experiments import factorial_replication as replication


class FactorialReplicationTests(unittest.TestCase):
    def test_paired_design_keeps_every_policy_and_primary_endpoint_per_case(self):
        with patch.object(replication, "SEEDS", (13, 29)), patch.object(replication, "CASES_PER_SEED_FAMILY", 2):
            rows, contrasts = replication.generate_pair_rows()
        self.assertEqual(len(rows), 80)
        self.assertEqual(len({(row["case"], row["policy"]) for row in rows}), 80)
        self.assertEqual({row["inspections"] for row in rows}, {8})
        for _, metric, contrast, _, _ in replication.PRIMARY:
            cases = contrasts[metric, contrast]
            self.assertEqual(len(cases), 20)
            self.assertEqual({case.seed for case in cases}, {13, 29})

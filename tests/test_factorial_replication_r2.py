from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import factorial_replication_r2 as replication


class FactorialReplicationFreezeTests(unittest.TestCase):
    def test_unfrozen_command_stops_before_generation_or_publication(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "reserved"
            with patch("sys.argv", ["factorial_replication_r2", "--freeze-commit", "unapproved", "--output", str(output)]), \
                 patch.object(replication, "_git", return_value="different-head"), \
                 patch.object(replication, "generate_scenarios") as generate, redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    replication.main()
                self.assertEqual(caught.exception.code, 2)
                generate.assert_not_called()
            self.assertFalse(output.exists())

    def test_freeze_requires_source_and_protocol_to_match_the_approved_commit(self):
        with patch.object(replication, "_git", side_effect=["sha", "tracked", " M experiments/runner.py"]):
            with self.assertRaisesRegex(ValueError, "must match"):
                replication._verify_freeze("sha")
        with patch.object(replication, "_git", side_effect=["sha", "tracked", ""]):
            self.assertEqual(replication._verify_freeze("sha"), "sha")

    def test_decisions_reject_missing_cases_and_use_strict_thresholds(self):
        base = {"family": "all", "n": 1500, "clusters": 30, "estimate": 0}
        completion = base | {"metric": "task_completion_rate", "contrast": "continue_agent_main", "ci_low": .02, "ci_high": .06}
        residual = base | {"metric": "remaining_invalid_artifacts", "contrast": "withdraw_with_agent_continuing",
                           "ci_low": -.5, "ci_high": -.2}
        decisions = replication._decisions([completion, residual])
        self.assertEqual([row["passes"] for row in decisions], [False, True])
        self.assertEqual([row["adjusted_one_sided_bound"] for row in decisions], [.02, -.2])
        with self.assertRaisesRegex(ValueError, "remaining_invalid_artifacts"):
            replication._decisions([completion, residual | {"n": 1499}])

    def test_noisy_runner_exports_matched_outcomes_on_development_seeds(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "development"
            with patch("sys.argv", ["factorial_replication_r2", "--freeze-commit", "test-sha", "--output", str(output)]), \
                 patch.object(replication, "_verify_freeze", return_value="test-sha"), \
                 patch.multiple(replication, SEEDS=(13, 29), CASES_PER_SEED_FAMILY=1, REPLICATES=50), redirect_stdout(StringIO()):
                replication.main()
            metadata = json.loads((output / "metadata.json").read_text(encoding="utf-8"))
            decisions = json.loads((output / "decisions.json").read_text(encoding="utf-8"))
            self.assertEqual((metadata["seeds"], metadata["scenarios"], metadata["rows"]), ([13, 29], 10, 40))
            self.assertEqual(metadata["validator"], {"false_positive": .02, "false_negative": .10})
            self.assertEqual({(row["n"], row["seed_blocks"]) for row in decisions}, {(10, 2)})

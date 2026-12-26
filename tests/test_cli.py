import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class BenchmarkCLITests(unittest.TestCase):
    def test_benchmark_writes_a_replayable_suite_and_all_three_comparisons(self):
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "run"
            command = [sys.executable, "-m", "agentlineage", "--output", str(output),
                       "--per-family", "2", "--bootstrap", "20"]
            subprocess.run(command, check=True, capture_output=True, text=True)
            public = [json.loads(line) for line in (output / "traces.jsonl").read_text().splitlines()]
            truth = [json.loads(line) for line in (output / "ground_truth.jsonl").read_text().splitlines()]
            self.assertEqual(len(public), 10)
            self.assertEqual({trace["scenario_id"] for trace in public},
                             {label["scenario_id"] for label in truth})
            self.assertTrue(all("family" not in trace and "faults" not in trace for trace in public))

            with (output / "scenario_metrics.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual({row["experiment"] for row in rows}, {"A", "B", "C"})
            comparisons = [row for row in rows if row["experiment"] == "C"]
            self.assertEqual(len(comparisons), 10 * 3 * 5)
            self.assertTrue(all(int(row["inspections"]) == int(row["budget_pct"]) * 40 // 100
                                for row in comparisons))
            self.assertTrue(all(row["recall"] in ("", "1.0") for row in comparisons
                                if row["budget_pct"] == "100"))
            self.assertTrue((output / "paired_differences.csv").is_file())
            self.assertTrue((output / "summary.csv").is_file())
            with (output / "attribution_alerts.csv").open(newline="") as handle:
                alerts = list(csv.DictReader(handle))
            self.assertTrue({row["policy"] for row in alerts}.issuperset({"validated", "oracle_observed"}))
            self.assertTrue(any(row["first_alert"] == "True" for row in alerts))

            before = (output / "summary.csv").read_bytes()
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual((output / "summary.csv").read_bytes(), before)

    def test_sensitivity_cli_exports_information_and_realized_recovery_cost(self):
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "audit"
            command = [sys.executable, "-m", "agentlineage.sensitivity", "--output", str(output),
                       "--replicates", "1", "--bootstrap", "5"]
            subprocess.run(command, check=True, capture_output=True, text=True)
            with (output / "information.csv").open(newline="") as handle:
                information = list(csv.DictReader(handle))
            self.assertEqual({row["policy"] for row in information}, {"periodic", "graph", "online", "partial"})
            with (output / "equal_cost.csv").open(newline="") as handle:
                matched = [row for row in csv.DictReader(handle) if row["mode"] == "matched"]
            self.assertEqual({row["inspections"] for row in matched}, {"2", "4", "8"})
            self.assertTrue(all(row["inspections"] == row["planned_inspections"] for row in matched))

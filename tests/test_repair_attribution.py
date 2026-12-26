import unittest
from unittest.mock import patch

from agentlineage.monitoring import Observation
from agentlineage.repair_attribution import evaluate_repairs
from agentlineage.scenarios import Event, Family, Plan, Scenario
from experiments.repair_attribution import _case_rows


def scenario(events, faults, deliverables):
    plan = Plan(events, frozenset(deliverables))
    origins = tuple(frozenset(faults) & (ancestors | {step}) for step, ancestors in enumerate(plan.ancestors()))
    return Scenario("example", Family.INDEPENDENT, 13, plan, (7,) * len(events), faults, origins)


class RepairAttributionTests(unittest.TestCase):
    def test_merge_requires_joint_repair(self):
        case = scenario((Event(0, "a", "left", 1, ()), Event(1, "b", "right", 1, ()),
                         Event(2, "c", "result", 1, (0, 1))), (0, 1), {"result"})
        result = evaluate_repairs(case)
        self.assertFalse(result.observed.task_success)
        self.assertEqual(result.minimal_repairs, ((0, 1),))
        self.assertEqual(result.decisive_steps, ())
        self.assertEqual([trial.outcome.task_success for trial in result.repairs], [False, False, True])

    def test_clean_reissue_succeeds_while_invalid_work_remains_elsewhere(self):
        case = scenario((Event(0, "a", "lot", 1, ()), Event(1, "b", "copy", 1, (0,)),
                         Event(2, "c", "lot", 2, ())), (0,), {"lot"})
        result = evaluate_repairs(case)
        self.assertTrue(result.observed.task_success)
        self.assertEqual(result.observed.invalid_active, 1)
        self.assertEqual(result.minimal_repairs, ())
        self.assertTrue(result.repairs[0].outcome.task_success)
        self.assertEqual(result.repairs[0].outcome.invalid_active, 0)

    def test_only_the_deliverable_fault_is_decisive(self):
        case = scenario((Event(0, "a", "side", 1, ()), Event(1, "b", "delivery", 1, ())), (0, 1), {"delivery"})
        result = evaluate_repairs(case)
        self.assertEqual(result.minimal_repairs, ((1,),))
        self.assertEqual(result.decisive_steps, (1,))
        repaired = next(trial for trial in result.repairs if trial.removed_origins == (1,))
        self.assertTrue(repaired.outcome.task_success)
        self.assertEqual(repaired.outcome.invalid_active, 1)

    def test_correct_author_does_not_credit_an_unrelated_publication(self):
        case = scenario((Event(0, "a", "side", 1, ()), Event(1, "a", "bad", 1, ()),
                         Event(2, "b", "delivery", 1, (1,))), (1,), {"delivery"})
        with patch("experiments.repair_attribution._observe", return_value=("seed", (Observation(2, True),))):
            record, alerts = _case_rows(case, prior_age=2)
        time_only = next(row for row in alerts if row["policy"] == "time_only")
        self.assertEqual(record["decisive_steps"], (1,))
        self.assertEqual(time_only["prediction"], 0)
        self.assertTrue(time_only["author_hit"])
        self.assertFalse(time_only["exact_origin_hit"])
        self.assertFalse(time_only["decisive_origin_hit"])

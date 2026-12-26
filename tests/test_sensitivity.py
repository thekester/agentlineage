from itertools import product
import unittest

from agentlineage.monitoring import InspectionMetadata, OnlineInspector, inspect_online, select_inspections
from agentlineage.sensitivity import topology_runs
from agentlineage.scenarios import Event
from agentlineage.workloads import TOPOLOGIES, make_plan, placement_pair, semantic_trace


class SensitivityTests(unittest.TestCase):
    def test_streaming_budget_rejects_a_mismatched_declared_horizon(self):
        event = Event(0, "intake", "a", 1, ())
        with self.assertRaisesRegex(ValueError, "ended before"):
            inspect_online(iter((event,)), OnlineInspector(2, 50), lambda step: 0, 13)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            inspect_online(iter((event, event)), OnlineInspector(1, 50), lambda step: 0, 13)

    def test_one_factor_latency_sweep_reuses_the_same_inspections_and_outcomes(self):
        rows, _, _ = topology_runs((13,))
        latency_sweep = [row for row in rows if row["topology"] == "random_dag" and row["agents"] == 4
                         and row["publications"] == 40 and row["budget_pct"] == 20 and row["policy"] == "periodic"
                         and row["placement"] == "uniform"]
        self.assertEqual({row["latency"] for row in latency_sweep}, {0, 1, 2, 4, 8})
        self.assertEqual(len({(row["origin"], row["schedule_seed"], row["mean_slot"], row["recall"])
                              for row in latency_sweep}), 1)

    def test_streaming_policy_gets_only_metadata_and_reads_current_selected_payloads(self):
        class Publication:
            parents = ()

            def __init__(self, step):
                self.step = step

            @property
            def origins(self):
                raise AssertionError("ground truth must be private to the evaluator")

            @property
            def quantity(self):
                raise AssertionError("payloads are available only through the gated reader")

        class CheckedInspector(OnlineInspector):
            def offer(self, notice):
                self_test.assertIs(type(notice), InspectionMetadata)
                self_test.assertFalse(hasattr(notice, "origins"))
                self_test.assertFalse(hasattr(notice, "quantity"))
                return super().offer(notice)

        self_test = self
        current = None
        reads = []

        def publications():
            nonlocal current
            for step in range(4):
                current = step
                yield Publication(step)
                if step in (1, 3):
                    self.assertIn(step, reads, "inspection must precede consumption of the next publication")

        def read_payload(step):
            self.assertEqual(step, current)
            self.assertIn(step, (1, 3))
            reads.append(step)
            return -1 if step == 1 else 2

        observations = inspect_online(publications(), CheckedInspector(4, 50), read_payload, 13)
        self.assertEqual(reads, [1, 3])
        self.assertEqual([(result.step, result.alert) for result in observations], [(1, True), (3, False)])

    def test_all_topologies_remain_acyclic_with_variable_agents_and_sizes(self):
        for topology, agents, publications in product(TOPOLOGIES, (2, 4, 8, 16), (20, 40, 80)):
            with self.subTest(topology=topology, agents=agents, publications=publications):
                plan = make_plan(topology, agents, publications, 13)
                self.assertEqual(len(plan.events), publications)
                self.assertEqual(len({event.agent for event in plan.events}), agents)
                self.assertTrue(all(parent < event.step for event in plan.events for parent in event.parents))
                conditioned, uniform = placement_pair(plan, 13)
                self.assertEqual(conditioned.plan, uniform.plan)
                self.assertGreaterEqual(sum(bool(roots) for roots in conditioned.origins), 3)

    def test_online_decision_is_irrevocable_and_budget_is_filled(self):
        left, right = OnlineInspector(4, 50), OnlineInspector(4, 50)
        common = InspectionMetadata(0, ())
        self.assertEqual(left.offer(common), right.offer(common))
        left_end = [InspectionMetadata(step, (0,)) for step in (1, 2, 3)]
        right_end = [InspectionMetadata(step, ()) for step in (1, 2, 3)]
        self.assertEqual(sum(map(left.offer, left_end)), 2)
        self.assertEqual(sum(map(right.offer, right_end)), 2)
        for budget in (5, 10, 20, 50, 100):
            plan = make_plan("diamond", 4, 20, 13)
            self.assertEqual(len(select_inspections(plan, "online", budget, 13)),
                             len(select_inspections(plan, "graph", budget, 13)))

    def test_semantic_corrections_can_clear_only_one_of_two_inherited_defects(self):
        trace = semantic_trace(13, "unit_stale")
        self.assertTrue(any(event.correction == "normalize_unit" and event.repairs == ("unit",) and event.origins
                            for event in trace.publications))
        self.assertTrue(any(event.correction == "refresh" and event.repairs and not event.origins
                            for event in trace.publications))
        self.assertNotEqual(trace.readings("quantity_only"), trace.readings("contract"))

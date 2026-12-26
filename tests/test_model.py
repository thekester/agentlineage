import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from agentlineage.model import choose_structured_action_diagnostic, format_prompt, replay, rollout
from agentlineage.model_study import frozen_examples, load_fixture, score_predictions
from agentlineage.scenarios import Event, Family, Plan, Scenario


class ModelTests(unittest.TestCase):
    def test_trial_sampling_options_are_sent_without_mutating_the_legacy_defaults(self):
        response = {"done_reason": "stop", "response": '{"action":"source"}'}
        with patch("agentlineage.model._request", return_value=response) as request:
            choose_structured_action_diagnostic("local", "prompt", ("source",), cpu=True, seed=82, temperature=.7)
            choose_structured_action_diagnostic("local", "prompt", ("source",), cpu=True)
        repeated, default = (call.args[1]["options"] for call in request.call_args_list)
        self.assertEqual((repeated["seed"], repeated["temperature"], repeated["num_gpu"]), (82, .7, 0))
        self.assertEqual((default["seed"], default["temperature"], default["num_gpu"]), (13, 0, 0))

    def test_structured_action_distinguishes_generation_format_and_catalog_failures(self):
        cases = (
            ({"done_reason": "length", "response": '{"action":"source"}'}, "generation_limit", None),
            ({"done_reason": "stop"}, "malformed_response", None),
            ({"done_reason": "stop", "response": '{"action": 3}'}, "malformed_response", None),
            ({"done_reason": "stop", "response": '{"action":"outside"}'}, "unsupported_action", None),
            ({"done_reason": "stop", "response": '{"action":"source"}'}, "accepted", "source"),
        )
        for response, status, action in cases:
            with self.subTest(status=status), patch("agentlineage.model._request", return_value=response):
                result = choose_structured_action_diagnostic("local", "prompt", ("source",))
                self.assertEqual((result.status, result.action), (status, action))

    def test_external_replay_fixture_rejects_an_inconsistent_action_label(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.jsonl"
            path.write_text('{"scenario_id":"case-7","step":0,"role":"intake","inputs":[],"expected":"source"}\n')
            self.assertEqual(load_fixture(path)[0].inputs, ())
            path.write_text(path.read_text().replace('"source"', '"combine"'))
            with self.assertRaisesRegex(ValueError, "expected action"):
                load_fixture(path)

    def test_rule_order_and_schema_order_can_be_changed_independently(self):
        original, original_schema = format_prompt("review", (), "original")
        reordered, same_schema = format_prompt("review", (), "rules_reversed")
        same_prompt, reordered_schema = format_prompt("review", (), "schema_reversed")
        self.assertNotEqual(original, reordered)
        self.assertEqual(list(original_schema), list(same_schema))
        self.assertEqual(original, same_prompt)
        self.assertEqual(list(reordered_schema), list(reversed(original_schema)))

    def test_controlled_replay_keeps_python_inputs_after_a_wrong_action(self):
        plan = Plan((Event(0, "intake", "a", 1, ()), Event(1, "review", "b", 1, (0,))), frozenset({"b"}))
        scenario = Scenario("test", Family.NOMINAL, 13, plan, (7, 8), (), (frozenset(),) * 2)
        decide = lambda event, inputs: "flag" if not inputs else "combine"
        controlled = replay(scenario, decide)
        _, _, interactive = rollout(scenario, decide)
        self.assertEqual([decision.expected for decision in controlled], ["source", "combine"])
        self.assertEqual([decision.expected for decision in interactive], ["source", "flag"])

    def test_replay_fixture_is_balanced_and_metrics_count_format_failures_as_wrong(self):
        examples, majority = frozen_examples(7)
        self.assertEqual((examples, majority), frozen_examples(7))
        self.assertEqual({action: sum(example.expected == action for example in examples)
                          for action in ("source", "combine", "flag")}, dict.fromkeys(("source", "combine", "flag"), 7))
        metrics = score_predictions([("source", "source"), ("combine", None), ("flag", "source")])
        self.assertEqual(metrics["accuracy"], 1 / 3)
        self.assertEqual(metrics["balanced_accuracy"], 1 / 3)
        self.assertEqual(metrics["format_error_rate"], 1 / 3)

    def test_format_failures_and_model_faults_have_separate_accounting(self):
        plan = Plan((Event(0, "intake", "a", 1, ()), Event(1, "review", "b", 1, (0,)),
                     Event(2, "dispatch", "c", 1, (1,))), frozenset({"c"}))
        scenario = Scenario("test", Family.NOMINAL, 13, plan, (7, 8, 9), (), (frozenset(),) * 3)
        choices = iter((None, "flag", "flag"))
        actual, quantities, decisions = rollout(scenario, lambda event, inputs: next(choices))
        self.assertEqual(quantities, (7, -1, -1))
        self.assertEqual(actual.faults, (1,))
        self.assertEqual(actual.origins, (frozenset(), frozenset({1}), frozenset({1})))
        self.assertEqual([decision.status for decision in decisions], ["format_error", "rule_error", "correct"])

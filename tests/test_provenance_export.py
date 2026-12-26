import json
import unittest

from agentlineage.provenance import publication_graph


class ProvenanceExportTests(unittest.TestCase):
    def test_exact_input_versions_and_independent_reissue(self):
        trace = {"scenario_id": "case-0001", "family": "corrected", "faults": [0], "events": [
            {"step": 0, "agent": "intake", "artifact": "lot", "version": 1, "parents": [], "quantity": -4},
            {"step": 1, "agent": "review", "artifact": "derived", "version": 1, "parents": [0], "quantity": -4},
            {"step": 2, "agent": "intake", "artifact": "lot", "version": 2, "parents": [], "quantity": 3},
        ]}
        graph = publication_graph(trace, "run-example")
        nodes = {":".join(node["@id"].rsplit(":", 2)[-2:]): node for node in graph}
        self.assertEqual(nodes["publish:1"]["prov:used"], [{"@id": nodes["version:0"]["@id"]}])
        self.assertEqual(nodes["publish:2"]["prov:used"], [])
        self.assertEqual(nodes["version:2"]["prov:wasGeneratedBy"], {"@id": nodes["publish:2"]["@id"]})
        self.assertEqual(nodes["version:2"]["al:artifactKey"], nodes["version:0"]["al:artifactKey"])
        serialized = json.dumps(graph)
        for field in ("wasRevisionOf", "wasDerivedFrom", "quantity", "family", "faults"):
            self.assertNotIn(field, serialized)

    def test_export_rejects_parent_outside_the_visible_order(self):
        with self.assertRaisesRegex(ValueError, "parent"):
            publication_graph({"scenario_id": "case", "events": [
                {"step": 0, "agent": "a", "artifact": "x", "version": 1, "parents": [1]},
            ]}, "run")

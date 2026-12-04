"""Reviewed ME edges are used in the graph; proposals stay separate."""
import json
from pathlib import Path
import tempfile
import unittest

from kg.build import apply_reviewed_prerequisites, build, graph_files


class ReviewedPrerequisitesTests(unittest.TestCase):
    def test_only_approved_edges_are_applied(self):
        courses = [{"topics": [{"id": "topic", "children": [{"id": "a"}, {"id": "b"}]}]}]
        rows = [{"id": "a", "requires": ["b", "c"], "edge_reviews": {"b": {"status": "approved", "by": "tech-pm"}}}]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reviews.jsonl"
            path.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
            apply_reviewed_prerequisites(courses, path)
            apply_reviewed_prerequisites(courses, path)
        self.assertEqual(courses[0]["topics"][0]["children"][0]["requires"], ["b"])

    def test_real_me_graph_accepts_reviewed_edges(self):
        root = Path(__file__).resolve().parent
        courses = [json.loads(path.read_text(encoding="utf-8")) for path in graph_files("*/courses/*.json", root / "me").values()]
        path = root / "me" / "prerequisite_proposals.jsonl"
        reviewed = {(row["id"], target) for row in map(json.loads, path.read_text(encoding="utf-8").splitlines())
                    for target, review in row.get("edge_reviews", {}).items() if review.get("status") == "approved"}
        self.assertEqual(len(reviewed), 30)
        apply_reviewed_prerequisites(courses, path)
        graph, _, _, errors = build(courses)
        self.assertEqual(errors, [])
        edges = {(edge["from"], edge["to"]) for edge in graph["edges"] if edge["type"] == "requires"}
        self.assertTrue(reviewed <= edges)


if __name__ == "__main__":
    unittest.main()

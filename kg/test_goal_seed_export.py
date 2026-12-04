"""The seed exporter must retain source-declared goal nodes and needs edges."""
import unittest

from kg.load_pg import goal_seed_gaps, source_goal_files


TARGETS = {"goal_ms", "goal_quant", "goal_upsc"}
MINIMUM = {"goal_ms": 9, "goal_quant": 241, "goal_upsc": 15}


class GoalSeedExportTests(unittest.TestCase):
    def test_deep_goal_seed_export_preserves_nodes_and_every_needs_edge(self):
        source = {graph: [goal for goal in goals if goal["id"] in TARGETS]
                  for graph, goals in source_goal_files().items()}
        source = {graph: goals for graph, goals in source.items() if goals}
        declared = {goal["id"]: len(goal["skills"])
                    for goals in source.values() for goal in goals}
        self.assertEqual(declared["goal_ms"], MINIMUM["goal_ms"])
        self.assertEqual(declared["goal_upsc"], MINIMUM["goal_upsc"])
        self.assertGreaterEqual(declared["goal_quant"], MINIMUM["goal_quant"])

        exported = {}
        for graph, goals in source.items():
            tables = {"kg_nodes": [], "kg_goals": [], "kg_edges": []}
            exported[graph] = tables
            for goal in goals:
                tables["kg_nodes"].append({"id": goal["id"]})
                tables["kg_goals"].append({"id": goal["id"]})
        for graph, goals in source.items():
            for goal in goals:
                for link in goal["skills"]:
                    target_graph = link.get("graph", graph)
                    edge_graph = target_graph if graph == "common" else graph
                    if edge_graph not in exported:
                        exported[edge_graph] = {"kg_nodes": [], "kg_goals": [], "kg_edges": []}
                    exported[edge_graph]["kg_edges"].append(
                        {"src": goal["id"], "dst": link["skill"], "type": "needs"}
                    )

        self.assertEqual(goal_seed_gaps(source, exported), [])

        for graph, goal_id in (("cs", "goal_ms"), ("common", "goal_upsc")):
            for table in ("kg_nodes", "kg_goals"):
                exported[graph][table] = [row for row in exported[graph][table] if row["id"] != goal_id]
        for graph in exported:
            exported[graph]["kg_edges"] = [
                edge for edge in exported[graph]["kg_edges"]
                if not (edge["src"] in {"goal_ms", "goal_upsc"}
                        or (edge["src"] == "goal_quant" and edge["dst"] == "linear_systems"))
            ]
        gaps = goal_seed_gaps(source, exported)
        missing_goal_links = sum(len(goal["skills"]) for goals in source.values() for goal in goals
                                 if goal["id"] in {"goal_ms", "goal_upsc"})
        missing_goal_links += sum(link["skill"] == "linear_systems"
                                  for goals in source.values() for goal in goals if goal["id"] == "goal_quant"
                                  for link in goal["skills"])
        self.assertEqual(len(gaps), missing_goal_links + 4)
        self.assertIn("cs/kg_nodes: missing goal node goal_ms", gaps)
        self.assertIn("common/kg_goals: missing goal goal_upsc", gaps)
        self.assertTrue(any("missing needs edge goal_quant->linear_systems" in gap for gap in gaps))


if __name__ == "__main__":
    unittest.main()

"""Build T216 teaching_source.v1 links from the packaged graph, without a database."""

from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path

from kg import release


SHARED = {"cs", "econ", "me"}
LICENCE_ORDER = {"internal": 0, "ship": 0, "ship_nc": 1, "link": 2}


def in_scope(graph, source_graph):
    return source_graph == graph or (graph in SHARED and source_graph == "common")


def source_status(resource):
    licence = (resource.get("licence") or "").strip()
    key = licence.upper().replace(" ", "-")
    if not key.startswith(("CC-BY-", "CC0", "APACHE-", "BSD-", "OGL", "GFDL-", "PSF-")) and key not in {
        "MIT", "MATPLOTLIB", "NCSA", "W3C-DOCUMENT-LICENSE-2023", "PUBLIC-DOMAIN-(HOME-PAGE-STATEMENT)",
    }:
        return None
    if not resource.get("sha256"):
        return "link" if (resource.get("url") or "").startswith(("https://", "http://")) else None
    return "ship_nc" if resource.get("nc") or "-NC" in key else "ship"


class Corpus:
    def __init__(self, seed, *, graph_root=release.HERE):
        self.seed = seed
        self.graphs = sorted(p.name for p in seed.iterdir() if p.is_dir())
        self.items = {}
        self.tests = defaultdict(set)
        self.derived = defaultdict(set)
        self.covers = defaultdict(dict)
        self.by_skill = defaultdict(set)
        self.sources = {}
        for graph in self.graphs:
            graph_dir = graph_root / graph
            ext_sources = graph_dir / "ext" / "sources.json"
            source_ids = {row["sha256"]: row["id"] for row in json.loads(ext_sources.read_text(encoding="utf-8"))} \
                if ext_sources.exists() else {}
            for note in release.read(graph, "kg_notes", seed):
                if not (note.get("note_text") or "").strip():
                    continue
                page = next((page for page in note.get("pages") or [] if type(page) is int and page > 0), None)
                self.sources[note["id"]] = {
                    "graph": graph, "source_id": note["id"], "source_kind": "note", "passage_id": note["id"],
                    "title": note["name"], "citation": f"{note['name']} (course notes)" + (f", p. {page}" if page else ""),
                    "page": page, "url": None, "licence": "institute", "status": "internal",
                }
            for resource in release.read(graph, "kg_resources", seed):
                if resource["role"] != "teach":
                    continue
                status = source_status(resource)
                if not status:
                    continue
                resource_id = resource["id"]
                self.sources[resource_id] = {
                    "graph": graph, "source_id": source_ids.get(resource.get("sha256"), resource_id),
                    "source_kind": "resource", "passage_id": None, "title": resource["name"],
                    "citation": resource.get("attribution") or resource["name"],
                    "page": None, "url": resource.get("url"), "licence": resource["licence"], "status": status,
                }
            for question in release.read(graph, "kg_questions", seed):
                if question["kind"] == "question":
                    self.items[question["id"]] = graph, question
        for graph in self.graphs:
            for edge in release.read(graph, "kg_edges", seed):
                src, dst = edge["src"], edge["dst"]
                weight = edge.get("w")
                if edge["type"] == "tests" and (weight is None or weight > 0):
                    self.tests[src].add(dst)
                elif edge["type"] == "derived_from":
                    self.derived[src].add(dst)
                elif edge["type"] == "covers" and src in self.sources and weight and weight > 0:
                    self.covers[src][dst] = weight
                    self.by_skill[dst].add(src)

    def teaching_row(self, item_id, search=None):
        graph, item = self.items[item_id]
        skills = self.tests[item_id]
        if not skills:
            return None
        reachable = set().union(*(self.by_skill[skill] for skill in skills))
        direct = self.derived[item_id]
        candidates = []
        for node_id in reachable | direct:
            source = self.sources.get(node_id)
            if not source or not in_scope(graph, source["graph"]):
                continue
            internal = source["source_kind"] == "note"
            matching = skills & self.covers[node_id].keys()
            if internal and node_id in direct:
                rank, confidence, method = 0, 1.0, "derived_from_edge"
                # The derived item is authored from this note; its tested skills carry the direct relation.
                matching = matching or skills
            elif matching:
                rank, confidence, method = (1, 0.7, "skill_covers") if internal else (2, 0.6, "skill_covers")
            else:
                continue
            sort_key = (rank, -len(matching), LICENCE_ORDER[source["status"]],
                        -sum(self.covers[node_id].get(skill, 0) for skill in sorted(matching)),
                        source["source_id"], node_id)
            row = {**source, "graph": graph, "item_id": item_id, "item_source": item.get("source"),
                   "provenance": "internal" if internal else "external_by_skill", "role": "teach",
                   "confidence": confidence, "method": method, "skill_ids": sorted(matching),
                   "span": None, "review_state": "auto"}
            candidates.append((sort_key, row))
        if candidates:
            return min(candidates, key=lambda candidate: candidate[0])[1]
        # T212 can inject an authorized, relevance-gated passage search when its index is available.
        # The fallback receives only scoped IDs and must return a teaching_source.v1 row.
        return search(item_id, graph, frozenset(skills)) if search else None

    def direct_baseline(self):
        return [row for item in sorted(self.items) if self.derived[item]
                if (row := self.teaching_row(item)) and row["method"] == "derived_from_edge"]

    def served_items(self):
        blocked = getattr(release, "serving_quarantine", release.g3_serving_quarantine)()
        for graph in self.graphs:
            for item, fails, _, _, _ in release.judge(graph, self.seed):
                if item["id"] not in blocked and "needs_figure" not in fails:
                    yield item["id"], graph, item.get("source")

@lru_cache(maxsize=6)
def _teaching_index(path, graph):
    index = defaultdict(list)
    with path.open(encoding="utf-8") as stream:
        rows = (json.loads(line) for line in stream if line.strip())
        for row in rows:
            if row["graph"] == graph and row["role"] == "teach" and row["review_state"] in {"auto", "approved"}:
                index[row["item_id"]].append(row)
    return dict(index)


def links_for_item(graph, item_id, seed=release.SEED):
    """Read release-bound teaching links after the caller authorizes a served item ID."""
    if graph not in {"common", "cs", "design", "econ", "founder", "me"}:
        return []
    path = seed / graph / "teaching_sources.jsonl"
    if not path.is_file():
        return []
    return _teaching_index(path, graph).get(item_id, [])


def rebuild(seed=release.SEED, *, search=None):
    corpus = Corpus(seed)
    rows = defaultdict(list)
    for item, _, _ in sorted(corpus.served_items()):
        if row := corpus.teaching_row(item, search):
            rows[row["graph"]].append(row)
    for graph in corpus.graphs:
        path = Path(seed) / graph / "teaching_sources.jsonl"
        path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows[graph]),
                        encoding="utf-8")
    return {graph: len(rows[graph]) for graph in corpus.graphs}

"""Build T216 teaching_source.v1 links from the packaged graph, without a database."""

from collections import defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from kg import release


SHARED = {"cs", "econ", "me"}
LICENCE_ORDER = {"internal": 0, "ship": 0, "ship_nc": 1, "link": 2}
CHUNK_CONFIDENCE = 0.5
CHUNK_TYPES = {"article", "book", "chapter", "guide", "lecture_notes", "notes", "reference",
               "slides", "syllabus", "transcript", "tutorial", "wiki_page"}
STOP_TERMS = set("about does from have into more most than that their them then there these they this those "
                 "through using what when where which while will with would your choose correct following".split())
V55_BASELINE = release.HERE / "gates" / "v55_bank_membership.json"


def check_bank_membership(seed=release.SEED, required=V55_BASELINE):
    """Fail a packaged build when a required v55 item disappears from its owning graph."""
    expected = json.loads(required.read_text(encoding="utf-8"))["required_by_graph"]
    quarantined = release.serving_quarantine()
    missing = {}
    for graph, ids in expected.items():
        actual = {row["id"] for row in release.read(graph, "kg_questions", seed) if row["kind"] == "question"}
        if absent := set(ids) - actual - quarantined:
            missing[graph] = absent
    if missing:
        details = "; ".join(f"{graph} missing {len(ids)} (e.g. {min(ids)})" for graph, ids in sorted(missing.items()))
        raise ValueError(f"v55 bank membership regression: {details}")


def teaching_sources_sha(graphs, seed=release.SEED):
    """Digest the teaching sidecars independently of bank_sha."""
    digest = hashlib.sha256()
    for graph in sorted(graphs):
        path = seed / graph / "teaching_sources.jsonl"
        if path.is_file():
            digest.update(f"{graph}/teaching_sources.jsonl\n".encode())
            digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def bind_teaching_digest(manifest_path, seed=release.SEED):
    """Bind sidecars only to a manifest for the current packaged bank."""
    current = json.loads(manifest_path.read_text(encoding="utf-8"))
    graphs = sorted(p.name for p in seed.iterdir() if p.is_dir())
    if current["bank_sha"] != release.bank_sha(graphs, seed):
        return False
    current["teaching_sources_sha"] = teaching_sources_sha(graphs, seed)
    manifest_path.write_text(json.dumps(current, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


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


def terms(text):
    return set(re.findall(r"[a-z][a-z0-9]{2,}", text.lower())) - STOP_TERMS


class ChunkSearch:
    """Local fallback over selected T212 chunks backed by published teaching resources."""

    def __init__(self, corpus, directory):
        self.corpus = corpus
        self.by_skill = defaultdict(list)
        for graph in corpus.graphs:
            path = directory / f"{graph}.jsonl"
            if not path.is_file():
                raise ValueError(f"missing passage input for graph {graph}")
            documents = {row["sha256"] for row in release.read(graph, "documents", corpus.seed)}
            published = defaultdict(set)
            for resource in release.read(graph, "kg_resources", corpus.seed):
                if (resource["role"] == "teach" and resource.get("sha256") in documents
                        and resource.get("licence") not in {"link_only", "internal_only", "proprietary"}):
                    published[resource["sha256"]].update(corpus.covers[resource["id"]])
            with path.open(encoding="utf-8") as rows:
                for line in rows:
                    if not line.strip():
                        continue
                    chunk = json.loads(line)
                    digest = chunk.get("source_sha256")
                    source = corpus.held.get((graph, digest))
                    skills = frozenset(chunk["skill_ids"])
                    if (not source or not skills & published[digest] or chunk["graph"] != graph
                            or chunk.get("kind") != "ext_chunk" or chunk.get("provenance") != "external"
                            or chunk.get("doc_type") not in CHUNK_TYPES or source["status"] not in {"ship", "ship_nc"}
                            or source["licence_id"] in {"link_only", "internal_only", "proprietary"}
                            or not source["licence_id"] or chunk.get("source_id") != source["id"]
                            or chunk.get("licence") != source["licence_id"] or chunk.get("status") != source["status"]
                            or chunk.get("archive_path") != source["archive_path"]):
                        continue
                    text_terms = terms(chunk["text"])
                    metadata = {name: chunk[name] for name in ("id", "source_id", "source_title", "citation",
                                                              "pages", "licence", "status")}
                    for skill in skills:
                        self.by_skill[graph, skill].append((metadata, skills, text_terms))

    def __call__(self, item_id, graph, skills):
        item = self.corpus.items[item_id][1]
        query_terms = terms(item.get("question_text") or "")
        best = None
        for source_graph in (graph, "common") if graph in SHARED else (graph,):
            for skill in sorted(skills):
                for chunk, tags, text_terms in self.by_skill[source_graph, skill]:
                    overlap = len(query_terms & text_terms)
                    if overlap < 3 or overlap * 4 < len(query_terms):
                        continue
                    matched = skills & tags
                    priority = (-len(matched), -overlap, LICENCE_ORDER[chunk["status"]], chunk["id"])
                    if best is None or priority < best[0]:
                        best = priority, chunk, matched
        if best is None:
            return None
        _, chunk, matched = best
        return {
            "graph": graph, "item_id": item_id, "item_source": item.get("source"), "source_id": chunk["source_id"],
            "source_kind": "ext_chunk", "passage_id": chunk["id"], "title": chunk["source_title"],
            "citation": chunk["citation"], "page": next(iter(chunk["pages"]), None), "url": None,
            "licence": chunk["licence"], "status": chunk["status"], "provenance": "external_by_search",
            "role": "teach", "confidence": CHUNK_CONFIDENCE, "method": "text_match", "skill_ids": sorted(matched),
            "span": None, "review_state": "auto",
        }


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
        self.held = {}
        for graph in self.graphs:
            graph_dir = graph_root / graph
            ext_sources = graph_dir / "ext" / "sources.json"
            held = json.loads(ext_sources.read_text(encoding="utf-8")) if ext_sources.exists() else []
            source_ids = {row["sha256"]: row["id"] for row in held}
            self.held.update({(graph, row["sha256"]): row for row in held})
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


def rebuild(seed=release.SEED, *, search=None, chunk_dir=None):
    corpus = Corpus(seed)
    if chunk_dir is not None:
        search = ChunkSearch(corpus, chunk_dir)
    rows = defaultdict(list)
    for item, _, _ in sorted(corpus.served_items()):
        if row := corpus.teaching_row(item, search):
            rows[row["graph"]].append(row)
    for graph in corpus.graphs:
        path = Path(seed) / graph / "teaching_sources.jsonl"
        path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows[graph]),
                        encoding="utf-8")
    return {graph: len(rows[graph]) for graph in corpus.graphs}

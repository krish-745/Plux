"""Read-only lookups on the course skill graph, for the lab.

The graph is built offline by stream 4 (`kg/build.py`) into `kg/<programme>/out/graph.json`. This module only reads
those files: `load()` reads them again (what "reset everything" does), it never rebuilds anything. Postgres is not
needed here; the lab shows what the built files say.

Node kinds: course, topic (has children), skill (leaf), goal, question, note. Edges: part_of (child -> parent),
requires (skill -> prerequisite), needs (goal -> skill, w), tests (question -> skill, w), covers (note -> skill, w),
derived_from (generated question -> note).
"""
from __future__ import annotations

import json
import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

KINDS = ('course', 'topic', 'skill', 'goal', 'question', 'note')
LIST_LIMIT = 50  # longest list of items a lookup shows; the count and ids are always complete


@dataclass
class Programme:
    id: str
    name: str
    nodes: dict[str, dict] = field(default_factory=dict)
    out: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))  # src -> edges
    into: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))  # dst -> edges


def _kind(node: dict) -> str:
    if node.get('type') in ('goal', 'question', 'note'):
        return node['type']
    return 'skill' if node.get('is_leaf') else 'topic'


def _label(node: dict) -> str:
    return node.get('name') or node.get('title') or node['id']


class Graph:
    """All programmes found under `kg_dir`. Thread-safe: a reload swaps the whole map at once."""

    def __init__(self, kg_dir: Path | None):
        self.kg_dir = kg_dir
        self._lock = threading.Lock()
        self._programmes: dict[str, Programme] = {}
        self.loaded_at: str | None = None
        self.load_ms: int | None = None
        self.error: str | None = None

    # ---- loading -------------------------------------------------------------------------------------------------

    def load(self) -> dict:
        """Read every `<kg_dir>/<programme>/out/graph.json`. Returns what was read; never raises."""
        started = time.perf_counter()
        programmes: dict[str, Programme] = {}
        error = None
        if self.kg_dir is None:
            error = 'No graph folder set (PROFESSOR_KG_DIR).'
        elif not self.kg_dir.is_dir():
            error = f'Graph folder not found: {self.kg_dir}'
        else:
            for path in sorted(self.kg_dir.glob('*/out/graph.json')):
                try:
                    programmes[path.parent.parent.name] = _read(path)
                except (OSError, ValueError, KeyError) as exc:
                    error = f'Could not read {path.parent.parent.name}/out/graph.json: {exc}'
            if not programmes and error is None:
                error = f'No */out/graph.json under {self.kg_dir}'
        with self._lock:
            self._programmes = programmes
            self.error = error
            self.loaded_at = time.strftime('%Y-%m-%dT%H:%M:%S')
            self.load_ms = round((time.perf_counter() - started) * 1000)
        return self.info()

    def info(self) -> dict:
        with self._lock:
            progs = []
            for p in self._programmes.values():
                counts = defaultdict(int)
                for n in p.nodes.values():
                    counts[n['kind']] += 1
                edges = sum(len(v) for v in p.out.values())
                progs.append({'id': p.id, 'name': p.name, 'counts': {k: counts[k] for k in KINDS}, 'edges': edges})
            return {'loaded': bool(self._programmes), 'error': self.error, 'loaded_at': self.loaded_at,
                    'load_ms': self.load_ms, 'programmes': progs}

    def _programme(self, programme: str) -> Programme:
        with self._lock:
            p = self._programmes.get(programme)
        if p is None:
            raise KeyError(f'Unknown programme: {programme}')
        return p

    # ---- lookups -------------------------------------------------------------------------------------------------

    def search(self, programme: str, q: str, kind: str | None = None, limit: int = 20) -> list[dict]:
        """Name or id contains every word of q. Goals, courses, topics and skills only: questions and notes are
        reached from their skills."""
        p = self._programme(programme)
        words = [w for w in q.lower().split() if w]
        kinds = {kind} if kind else {'goal', 'course', 'topic', 'skill'}
        hits = []
        for n in p.nodes.values():
            if n['kind'] not in kinds:
                continue
            hay = f"{n['id']} {n['label']}".lower()
            if all(w in hay for w in words):
                hits.append(n)
        order = {k: i for i, k in enumerate(('goal', 'course', 'topic', 'skill'))}
        hits.sort(key=lambda n: (order.get(n['kind'], 9), len(n['label']), n['id']))
        return [_brief(n) for n in hits[:limit]]

    def lookup(self, programme: str, node_id: str) -> dict:
        """Everything the lab shows about one node. KeyError if it isn't in the graph."""
        p = self._programme(programme)
        node = p.nodes.get(node_id)
        if node is None:
            raise KeyError(f'Not in the {programme} graph: {node_id}')
        kind = node['kind']
        started = time.perf_counter()
        result: dict = {'node': _brief(node, full=True), 'path': self._path_up(p, node_id), 'lists': {}}
        lists = result['lists']

        if kind in ('course', 'topic'):
            lists['children'] = self._edge_list(p, p.into[node_id], 'part_of', 'src')
            leaves = self._leaves(p, node_id)
            lists['skills under it'] = _limited([_brief(p.nodes[i]) for i in sorted(leaves)])
        if kind == 'skill':
            lists['needs first'] = self._edge_list(p, p.out[node_id], 'requires', 'dst')
            lists['all earlier skills'] = _limited(
                [dict(_brief(p.nodes[i]), depth=d) for i, d in self._prereq_chain(p, node_id)])
            lists['needed by'] = self._edge_list(p, p.into[node_id], 'requires', 'src')
            lists['goals that need it'] = self._edge_list(p, p.into[node_id], 'needs', 'src')
            lists['notes'] = self._edge_list(p, p.into[node_id], 'covers', 'src')
            lists['questions'] = self._edge_list(p, p.into[node_id], 'tests', 'src')
        if kind == 'goal':
            lists['skills it needs'] = self._edge_list(p, p.out[node_id], 'needs', 'dst')
            by_course = defaultdict(int)
            for e in p.out[node_id]:
                if e['type'] == 'needs' and e['dst'] in p.nodes:
                    by_course[p.nodes[e['dst']].get('course_id') or '?'] += 1
            result['by_course'] = sorted(({'course_id': c, 'skills': n} for c, n in by_course.items()),
                                         key=lambda r: -r['skills'])
        if kind == 'question':
            lists['tests skills'] = self._edge_list(p, p.out[node_id], 'tests', 'dst')
            lists['written from note'] = self._edge_list(p, p.out[node_id], 'derived_from', 'dst')
        if kind == 'note':
            lists['covers skills'] = self._edge_list(p, p.out[node_id], 'covers', 'dst')
            lists['questions written from it'] = self._edge_list(p, p.into[node_id], 'derived_from', 'src')
        result['lookup_ms'] = round((time.perf_counter() - started) * 1000, 2)
        return result

    # ---- helpers -------------------------------------------------------------------------------------------------

    def _edge_list(self, p: Programme, edges: list[dict], etype: str, end: str) -> dict:
        items = []
        for e in edges:
            if e['type'] != etype or e[end] not in p.nodes:
                continue
            item = _brief(p.nodes[e[end]])
            if e.get('w') is not None:
                item['w'] = e['w']
            items.append(item)
        items.sort(key=lambda i: (-(i.get('w') or 0), i['label']))
        return _limited(items)

    def _path_up(self, p: Programme, node_id: str) -> list[dict]:
        """First part_of chain up to a course (a ref can give a node several parents; this follows the first)."""
        path, seen, at = [], {node_id}, node_id
        while True:
            parents = [e['dst'] for e in p.out[at] if e['type'] == 'part_of' and e['dst'] not in seen]
            if not parents or parents[0] not in p.nodes:
                break
            at = parents[0]
            seen.add(at)
            path.append(_brief(p.nodes[at]))
        return list(reversed(path))

    def _leaves(self, p: Programme, node_id: str) -> set[str]:
        out, stack, seen = set(), [node_id], {node_id}
        while stack:
            at = stack.pop()
            for e in p.into[at]:
                if e['type'] != 'part_of' or e['src'] in seen:
                    continue
                seen.add(e['src'])
                if p.nodes.get(e['src'], {}).get('kind') == 'skill':
                    out.add(e['src'])
                stack.append(e['src'])
        return out

    def _prereq_chain(self, p: Programme, node_id: str) -> list[tuple[str, int]]:
        """Every skill reached by walking requires down, nearest first. A topic prerequisite counts as its leaves."""
        order: list[tuple[str, int]] = []
        seen = {node_id}
        frontier = [node_id]
        depth = 0
        while frontier:
            depth += 1
            nxt = []
            for at in frontier:
                for e in p.out[at]:
                    if e['type'] != 'requires':
                        continue
                    targets = [e['dst']]
                    if p.nodes.get(e['dst'], {}).get('kind') in ('topic', 'course'):
                        targets = sorted(self._leaves(p, e['dst']))
                    for t in targets:
                        if t in seen or t not in p.nodes:
                            continue
                        seen.add(t)
                        order.append((t, depth))
                        nxt.append(t)
            frontier = nxt
        return order


def _read(path: Path) -> Programme:
    data = json.loads(path.read_text(encoding='utf-8'))
    meta = data.get('program') or {}
    p = Programme(id=path.parent.parent.name, name=meta.get('program_name') or path.parent.parent.name)
    for c in data.get('courses', []):
        cid = c['course_id']
        p.nodes[cid] = {'id': cid, 'kind': 'course', 'label': c.get('course_name') or cid, 'course_id': cid,
                        'semester': c.get('semester'), 'course_type': c.get('course_type')}
    for n in data['nodes']:
        node = {k: v for k, v in n.items() if k not in ('is_leaf', 'type')}
        node['kind'] = _kind(n)
        node['label'] = _label(n)
        p.nodes[n['id']] = node
    for e in data['edges']:
        edge = {'src': e['from'], 'dst': e['to'], 'type': e['type'], 'w': e.get('w')}
        p.out[edge['src']].append(edge)
        p.into[edge['dst']].append(edge)
    return p


def _brief(node: dict, full: bool = False) -> dict:
    keep = ('id', 'kind', 'label', 'course_id')
    extra = ('source', 'status', 'source_kind', 'format', 'marks', 'semester', 'course_type')
    out = {k: node[k] for k in keep if node.get(k) is not None}
    for k in extra if full else ('source_kind', 'format', 'status'):
        if node.get(k) is not None:
            out[k] = node[k]
    return out


def _limited(items: list[dict]) -> dict:
    """The first LIST_LIMIT items to show, and every id, so a saved reference can be compared in full."""
    return {'count': len(items), 'items': items[:LIST_LIMIT], 'ids': [i['id'] for i in items]}

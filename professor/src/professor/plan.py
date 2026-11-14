"""Make a plan: the real graph (Postgres) run through stream 5's engine, unchanged.

The engine plans over "cards". Here a card is a graph topic (the topic its skills sit directly under) and a
journey is a goal, so no hand-written card map or sample data is involved:

- card leaves      = the skills directly under the topic
- card prerequisites = derived by the engine from skill `requires` edges (as it always does)
- journey (goal)   = every topic holding a skill the goal needs; weight from the goal's `needs` weight
                     (1.0 or 0.7 -> core, 0.4 -> support, 0.2 -> stretch)
- order            = prerequisite order between those topics, then course semester
- programme        = only topics taught in a course of that programme (cse | aids)

A plan is `next_step` asked again and again, assuming the student clears each step, so the lab can show the
order the engine would walk. Courses the student says they finished count as grade evidence (the engine then
offers a test-out); topics marked proven count as passed checks that meet the bar.
"""
from __future__ import annotations

import graphlib
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .config import PACKAGE_ROOT

WEIGHTS = ((0.7, 'core'), (0.4, 'support'), (0.0, 'stretch'))
PROGRAMMES = ('cse', 'aids')
MAX_STEPS = 40
ITEMS_PER_STEP = 3


def import_engine(engine_dir: Path | None = None):
    """The engine lives at the repo root (`engine/`, stream 5). Returns (module bundle, error)."""
    try:
        import engine  # noqa: F401
    except ImportError:
        root = engine_dir or PACKAGE_ROOT.parent
        if (root / 'engine' / '__init__.py').exists() and str(root) not in sys.path:
            sys.path.insert(0, str(root))
    try:
        from engine import cards, next_step, types  # next_step is the function (engine/__init__ re-exports it)
        return (cards, next_step, types), None
    except ImportError as exc:
        return None, (f'The engine is not importable ({exc}). It is on wbs/5.1-research; run the server from a '
                      'tree that has engine/ at the root, or set PROFESSOR_ENGINE_DIR.')


def _weight(w: float) -> str:
    return next(name for floor, name in WEIGHTS if w >= floor)


@dataclass
class _Data:
    loaded_at: str
    names: dict[str, str]
    topic_skills: dict[str, tuple[str, ...]]
    topic_course: dict[str, str]
    topic_programmes: dict[str, set[str]]
    course_info: dict[str, dict]
    needs: dict[str, dict[str, float]]  # goal -> skill -> weight
    goals: list[dict]
    graph: Any  # engine.cards.Graph
    build_ms: int


class Planner:
    """Reads the planning data from the graph database once per graph load."""

    def __init__(self, graph, engine_dir: Path | None = None):
        self.graph = graph
        self.engine_dir = engine_dir
        self._data: _Data | None = None
        self._cmaps: dict[tuple[str, str], Any] = {}
        self._lock = threading.Lock()

    # ---- data ----------------------------------------------------------------------------------------------------

    def _load(self, cards_mod) -> _Data:
        key = getattr(self.graph, 'loaded_at', '')
        if self._data is not None and self._data.loaded_at == key:
            return self._data
        t0 = time.perf_counter()
        rows = self.graph._rows
        names = dict(rows('SELECT id, name FROM kg_topics UNION ALL SELECT id, name FROM kg_skills '
                          'UNION ALL SELECT id, name FROM kg_courses UNION ALL SELECT id, name FROM kg_goals'))
        edges = rows("SELECT e.src, e.dst, e.type, e.w, a.kind FROM kg_edges e JOIN kg_nodes a ON a.id = e.src "
                     "WHERE e.type IN ('part_of','requires','needs')")
        topic_skills: dict[str, list[str]] = {}
        needs: dict[str, dict[str, float]] = {}
        graph_edges = []
        for src, dst, typ, w, src_kind in edges:
            if typ == 'needs':
                needs.setdefault(src, {})[dst] = float(w or 0)
                continue
            graph_edges.append({'from': src, 'to': dst, 'type': typ})
            if typ == 'part_of' and src_kind == 'skill':
                topic_skills.setdefault(dst, []).append(src)
        course_info = {cid: {'id': cid, 'name': names.get(cid, cid), 'code': code, 'semester': sem,
                             'programmes': list(progs or [])}
                       for cid, code, sem, progs in rows('SELECT id, course_code, semester, programmes FROM kg_courses')}
        topic_programmes: dict[str, set[str]] = {}
        topic_course: dict[str, str] = {}
        for node, course in rows("SELECT c.node_id, c.course_id FROM kg_node_courses c JOIN kg_nodes n "
                                 "ON n.id = c.node_id AND n.kind = 'topic'"):
            if node not in topic_skills:
                continue
            info = course_info.get(course)
            if info:
                topic_programmes.setdefault(node, set()).update(info['programmes'])
                prev = topic_course.get(node)
                if prev is None or (info['semester'] or 99, course) < (course_info[prev]['semester'] or 99, prev):
                    topic_course[node] = course
        goals = [{'id': g, 'name': names.get(g, g), 'skills': len(s)} for g, s in sorted(needs.items())]
        data = _Data(key, names, {t: tuple(sorted(set(s))) for t, s in topic_skills.items()}, topic_course,
                     topic_programmes, course_info, needs, goals,
                     cards_mod.Graph.from_graph_json({'edges': graph_edges}),
                     round((time.perf_counter() - t0) * 1000))
        self._data, self._cmaps = data, {}
        return data

    def _card_map(self, mods, data: _Data, programme: str, goal: str):
        cards_mod = mods[0]
        key = (programme, goal)
        if key in self._cmaps:
            return self._cmaps[key]
        topics = sorted(t for t, progs in data.topic_programmes.items() if programme in progs)
        need = data.needs.get(goal, {})
        raw = [{'id': t, 'name': data.names.get(t, t), 'topics': list(data.topic_skills[t]), 'journeys': []}
               for t in topics]
        plain = cards_mod.build_card_map(raw, data.graph)  # card prerequisites come from the engine
        weight = {t: max((need[s] for s in data.topic_skills[t] if s in need), default=None) for t in topics}
        journey = {t for t, w in weight.items() if w is not None}

        def sem(t: str) -> tuple:
            c = data.topic_course.get(t)
            return ((data.course_info[c]['semester'] or 99) if c else 99, c or '', data.names.get(t, t))

        sorter = graphlib.TopologicalSorter({t: {r for r in plain.card_requires.get(t, ()) if r in journey}
                                             for t in journey})
        order: list[str] = []
        try:
            sorter.prepare()
            while sorter.is_active():
                ready = sorted(sorter.get_ready(), key=sem)
                order.extend(ready)
                sorter.done(*ready)
        except graphlib.CycleError:
            order = sorted(journey, key=sem)
        pos = {t: i + 1 for i, t in enumerate(order)}
        for r in raw:
            if r['id'] in journey:
                r['journeys'] = [{'journey_id': goal, 'branch': data.topic_course.get(r['id'], ''),
                                  'weight': _weight(weight[r['id']]), 'order': pos[r['id']]}]
        cmap = cards_mod.build_card_map(raw, data.graph)
        self._cmaps[key] = cmap
        return cmap

    def context(self, programme: str, goal: str):
        """(engine modules, planning data, card map) for one programme and goal; raises ValueError if unusable."""
        mods, err = import_engine(self.engine_dir)
        if err:
            raise ValueError(err)
        if programme not in PROGRAMMES:
            raise ValueError(f'programme must be one of {", ".join(PROGRAMMES)}')
        with self._lock:
            data = self._load(mods[0])
            if goal not in data.needs:
                raise ValueError(f'unknown goal {goal}')
            return mods, data, self._card_map(mods, data, programme, goal)

    # ---- API -----------------------------------------------------------------------------------------------------

    def options(self) -> dict:
        mods, err = import_engine(self.engine_dir)
        if err:
            return {'ok': False, 'error': err}
        with self._lock:
            data = self._load(mods[0])
        return {'ok': True, 'programmes': list(PROGRAMMES), 'goals': data.goals,
                'courses': sorted(data.course_info.values(), key=lambda c: (c['semester'] or 99, c['name']))}

    def plan(self, *, programme: str, goal: str, done_courses: list[str] = (), proven_topics: list[str] = (),
             minutes: int = 30, steps: int = 12, evidence_rows: list[dict] = (), with_states: bool = False) -> dict:
        """Step 1 comes from what the student has really shown (finished courses, `evidence_rows` from
        student_evidence, `proven_topics` for lab what-ifs). Later steps preview the order if each step is passed."""
        t0 = time.perf_counter()
        mods, err = import_engine(self.engine_dir)
        if err:
            return {'ok': False, 'error': err}
        cards_mod, next_step, types = mods
        if programme not in PROGRAMMES:
            return {'ok': False, 'error': f'programme must be one of {", ".join(PROGRAMMES)}'}
        with self._lock:
            data = self._load(cards_mod)
            if goal not in data.needs:
                return {'ok': False, 'error': f'unknown goal {goal}'}
            cmap = self._card_map(mods, data, programme, goal)
        built_ms = round((time.perf_counter() - t0) * 1000)

        now = datetime(2026, 11, 14)
        evidence: list = []
        n = 0
        # Times only order the evidence: course grades first, then what the student did, then the preview.
        clock = {'t': datetime(2000, 1, 1)}

        def add(leaf: str, kind: str, strength: str, unseen=False, alone=False, at=None, passed=True, item=None):
            nonlocal n
            n += 1
            if at is None:
                clock['t'] += timedelta(seconds=1)
                at = clock['t']
            evidence.append(types.Evidence(id=f'e{n}', leaf=leaf, passed=passed, strength=strength, at=at,
                                           item_id=item or f'i{n}', unseen=unseen, alone=alone, kind=kind))

        def prove(card_id: str):
            leaves = sorted(cmap.cards[card_id].leaves)
            add(leaves[0], 'check', 'strong', unseen=True, alone=True)
            add(leaves[-1], 'check', 'strong')

        done = set(done_courses)
        claimed = [t for t, c in data.topic_course.items() if c in done and t in cmap.cards]
        for t in claimed:
            for leaf in sorted(cmap.cards[t].leaves):
                add(leaf, 'grade', 'medium')
        for t in proven_topics:
            if t in cmap.cards:
                prove(t)
        used = 0
        for r in evidence_rows:
            if r['skill_id'] not in cmap.leaf_to_cards:
                continue  # a skill outside this programme's topics
            at = datetime.fromisoformat(str(r['at'])).astimezone(timezone.utc).replace(tzinfo=None)
            clock['t'] = max(clock['t'], at)
            item = r.get('item_id') or f"row{r['id']}"
            add(r['skill_id'], r['kind'], r['strength'], r.get('unseen', False), r.get('alone', False), at,
                r['passed'], item)
            used += 1
            if r['passed'] and r['source'] in ('placement', 'placement_course'):
                # Lenient on purpose (agreed 2026-11-14): one right placement answer proves the topic, so the
                # pass also stands in for the bar's second item. The engine's bar itself is unchanged.
                add(r['skill_id'], r['kind'], 'strong', True, True, at, True, f'{item}:placement')
        clock['t'] = max(clock['t'], datetime(2100, 1, 1))  # the preview comes after everything real

        journey = cmap.journey(goal)
        student = types.StudentSnapshot(student_id='lab', journeys=(types.Journey(goal, lead=True),),
                                        evidence=tuple(evidence), now=now)
        now_states = {c.id: cards_mod.card_state(c, student.evidence) for c, _ in journey}
        start_ready = cards_mod.readiness(cmap, goal, now_states)
        states = [{'id': c.id, 'name': c.name, 'course': data.course_info.get(data.topic_course.get(c.id), {}).get('name'),
                   'semester': data.course_info.get(data.topic_course.get(c.id), {}).get('semester'),
                   'weight': m.weight, 'order': m.order, 'proof': now_states[c.id].proof,
                   'leaves_seen': now_states[c.id].leaves_seen, 'leaves_total': now_states[c.id].leaves_total,
                   'failing': list(now_states[c.id].failing_leaves),
                   'test_out_offered': now_states[c.id].test_out_offered} for c, m in journey] if with_states else None
        out_steps = []
        for i in range(max(1, min(steps, MAX_STEPS))):
            st = next_step(student, minutes, cmap)
            out_steps.append(self._describe(i + 1, st, cmap, data, goal) | {'preview': i > 0})
            if st.kind == 'none' or st.card_id is None:
                break
            prove(st.card_id)  # assume the student clears it, then ask again
            student = types.StudentSnapshot(student_id='lab', journeys=student.journeys, evidence=tuple(evidence),
                                            now=now)
        weights: dict[str, int] = {}
        for _, m in journey:
            weights[m.weight] = weights.get(m.weight, 0) + 1
        return {
            'ok': True, 'programme': programme, 'goal': {'id': goal, 'name': data.names.get(goal, goal)},
            'minutes': minutes,
            'journey': {'topics': len(journey), 'by_weight': weights, 'cards_in_programme': len(cmap.cards),
                        'readiness_now': start_ready},
            'claimed_topics': len(claimed), 'evidence_used': used, 'steps': out_steps,
            'graph_loaded_at': data.loaded_at, 'states': states,
            'timing': {'data_ms': data.build_ms, 'plan_ms': round((time.perf_counter() - t0) * 1000) - built_ms,
                       'map_ms': built_ms},
        }

    def _describe(self, i: int, st, cmap, data: _Data, goal: str) -> dict:
        row: dict[str, Any] = {'n': i, 'kind': st.kind, 'reason': st.reason, 'minutes': st.minutes,
                               'support': st.support, 'facts': dict(st.facts)}
        if st.card_id:
            card = cmap.cards[st.card_id]
            course = data.topic_course.get(st.card_id)
            m = next((m for m in card.journeys if m.journey_id == goal), None)
            row.update({
                'topic': {'id': st.card_id, 'name': card.name},
                'course': data.course_info.get(course, {}).get('name') if course else None,
                'semester': data.course_info.get(course, {}).get('semester') if course else None,
                'weight': m.weight if m else 'prerequisite',
                'skills': [{'id': s, 'name': data.names.get(s, s)} for s in st.leaves[:12]],
                'skill_count': len(st.leaves),
                'needs_first': sorted(data.names.get(c, c) for c in cmap.card_requires.get(st.card_id, ()))[:8],
            })
            if 'blocks' in row['facts']:
                row['facts']['blocks'] = data.names.get(row['facts']['blocks'], row['facts']['blocks'])
        return row

    def materials(self, skills: list[str]) -> dict:
        """Retrieval for one step: the notes that cover its skills and the questions that test them."""
        if not skills:
            return {'notes': [], 'questions': []}
        notes = self.graph._rows(
            "SELECT n.id, n.name, count(*) AS hits FROM kg_edges e JOIN kg_notes n ON n.id = e.src "
            "WHERE e.type = 'covers' AND e.dst = ANY(%s) GROUP BY 1, 2 ORDER BY hits DESC, 1 LIMIT %s",
            (skills, ITEMS_PER_STEP))
        qs = self.graph._rows(
            "SELECT q.id, left(regexp_replace(coalesce(q.question_text, ''), '\\s+', ' ', 'g'), 140), q.difficulty, "
            "count(*) AS hits FROM kg_edges e JOIN kg_questions q ON q.id = e.src "
            "WHERE e.type = 'tests' AND e.dst = ANY(%s) AND q.kind = 'question' "
            "GROUP BY 1, 2, 3 ORDER BY hits DESC, q.difficulty NULLS LAST, 1 LIMIT %s",
            (skills, ITEMS_PER_STEP))
        return {'notes': [{'id': i, 'name': nm} for i, nm, _ in notes],
                'questions': [{'id': i, 'text': t, 'difficulty': d} for i, t, d, _ in qs]}

"""Ask the Professor: a question answered from our own notes, with the sources and every step shown.

1. Search words: the question's words, stemmed by Postgres, minus words that ask *how* to answer ("explain",
   "student", "three sentences") rather than *what* about.
2. Skills: skills whose whole name (or an alias) appears in the question. Notes that cover them get a boost.
3. Notes: BM25 over each note's title and text (rare words count more), plus a title bonus and the skill boost.
   The index is built in memory once per graph load (about a second for 1,672 notes); a search takes milliseconds.
4. The model gets the top notes only, never a question or answer from an exam paper (CLAUDE.md "Never"), and is
   told to answer from them and cite [N1], [N2]. With no notes found it is told to say the notes don't cover it.
5. Citations are checked: which notes the answer cites, and any it cites that it was not given.

Every step is returned in `trace` with its time and what it found, so the lab can show it without Langfuse.
"""
from __future__ import annotations

import math
import re
import threading
import time
from collections import defaultdict
from typing import Any

K1, B = 1.2, 0.75
TITLE_BONUS = 1.0  # times the word's rarity, when the word is in the note's title
SKILL_BOOST = 6.0  # per matched skill the note covers
MIN_SCORE = 4.0  # below this a note is not a source
REL_CUTOFF = 0.4  # nor is a note scoring under this share of the best note
NOTE_CHARS = 1800  # note text sent to the model, per note

# Words that say how to answer, not what about. Kept short and visible in the trace.
PROMPT_WORDS = {
    'explain', 'describ', 'tell', 'give', 'show', 'teach', 'help', 'understand', 'simpl', 'simpli', 'brief',
    'briefli', 'short', 'detail', 'student', 'year', 'second-year', 'first-year', 'third-year', 'final-year',
    'begin', 'beginn', 'sentenc', 'word', 'line', 'paragraph', 'point', 'one', 'two', 'three', 'four', 'five',
    'first', 'second', 'third', 'like', 'pleas', 'mean', 'use', 'way', 'exampl', 'differ', 'work', 'question',
    'answer', 'need', 'know', 'want', 'learn', 'easi',
}

SYSTEM = (
    "You are Funda's Professor, answering a college student. Answer ONLY from the numbered notes below. After each "
    "claim, cite the note it came from like [N1]. If the notes do not cover the question, say so in one sentence "
    "and do not answer from general knowledge. Keep to what the student asked for (length, level)."
)
SYSTEM_EMPTY = (
    "You are Funda's Professor. The course notes have nothing on this question. Say so in one or two sentences, "
    "and suggest the student ask about a topic from their courses. Do not answer from general knowledge."
)

CITE = re.compile(r'\[N(\d+)\]')


class NoteIndex:
    def __init__(self, graph):
        self.graph = graph
        self._key: str | None = None
        self._lock = threading.Lock()

    def _ensure(self) -> None:
        key = getattr(self.graph, 'loaded_at', '')
        if self._key == key:
            return
        with self._lock:
            if self._key == key:
                return
            t0 = time.perf_counter()
            rows = self.graph._rows(
                "SELECT n.id, t.lexeme, coalesce(array_length(t.positions, 1), 1), "
                "t.lexeme = ANY(tsvector_to_array(to_tsvector('english', n.name))) "
                "FROM kg_notes n, unnest(to_tsvector('english', n.name || ' ' || coalesce(n.note_text, ''))) t")
            post: dict[str, dict[str, int]] = defaultdict(dict)
            length: dict[str, int] = defaultdict(int)
            title: dict[str, set[str]] = defaultdict(set)
            for nid, lex, f, in_title in rows:
                post[lex][nid] = f
                length[nid] += f
                if in_title:
                    title[nid].add(lex)
            # Skills by the words of their name and aliases: a skill matches when all its words are in the question.
            skills: list[tuple[str, str, frozenset[str]]] = []
            for sid, name, words in self.graph._rows(
                    "SELECT s.id, s.name, tsvector_to_array(to_tsvector('english', s.name)) FROM kg_skills s "
                    "UNION ALL SELECT s.id, s.name, tsvector_to_array(to_tsvector('english', a)) "
                    "FROM kg_skills s, unnest(coalesce(s.aliases, '{}')) a"):
                if words:
                    skills.append((sid, name, frozenset(words)))
            covers: dict[str, set[str]] = defaultdict(set)
            for note, skill in self.graph._rows("SELECT src, dst FROM kg_edges WHERE type = 'covers'"):
                covers[skill].add(note)
            note_course = {}
            course_names = dict(self.graph._rows('SELECT id, name FROM kg_courses'))
            course_of = getattr(self.graph, '_course_of', {})
            for skill, notes in covers.items():
                c = course_of.get(skill)
                for n in notes:
                    if c and n not in note_course:
                        note_course[n] = course_names.get(c, c)
            self.post, self.length, self.title = dict(post), dict(length), dict(title)
            self.n = max(1, len(length))
            self.avg = sum(length.values()) / self.n if length else 1.0
            self.skills, self.covers, self.note_course = skills, covers, note_course
            self.build_ms = round((time.perf_counter() - t0) * 1000)
            self._key = key

    def words(self, question: str) -> tuple[list[str], list[str]]:
        lex = [r[0] for r in self.graph._rows(
            "SELECT unnest(tsvector_to_array(to_tsvector('english', %s)))", (question,))]
        kept = [w for w in lex if w not in PROMPT_WORDS]
        return kept, [w for w in lex if w in PROMPT_WORDS]

    def search(self, question: str, k: int = 4) -> dict[str, Any]:
        self._ensure()
        t0 = time.perf_counter()
        words, dropped = self.words(question)
        wset = set(words)
        matched = [(sid, name) for sid, name, ws in self.skills if ws <= wset]
        matched = list(dict.fromkeys(matched))  # name and alias can both match
        # Prefer the longest skill names: "binary search tree" over "tree".
        longest = max((len(ws) for _, _, ws in self.skills if ws <= wset), default=0)
        boosted = {sid for sid, _, ws in self.skills if ws <= wset and len(ws) == longest}
        score: dict[str, float] = defaultdict(float)
        why: dict[str, list[str]] = defaultdict(list)
        rarity = {}
        for w in words:
            p = self.post.get(w, {})
            rarity[w] = round(math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5)), 2) if p else None
            if not p:
                continue
            idf = rarity[w]
            for nid, f in p.items():
                score[nid] += idf * f * (K1 + 1) / (f + K1 * (1 - B + B * self.length[nid] / self.avg))
                if w in self.title.get(nid, ()):
                    score[nid] += TITLE_BONUS * idf
                why[nid].append(w)
        for sid in boosted:
            for nid in self.covers.get(sid, ()):
                score[nid] += SKILL_BOOST
                why[nid].append(f'skill:{sid}')
        ranked = sorted(score.items(), key=lambda x: (-x[1], x[0]))
        floor = max(MIN_SCORE, REL_CUTOFF * ranked[0][1]) if ranked else MIN_SCORE
        top = [(nid, s) for nid, s in ranked if s >= floor][:k]
        rows = {r[0]: r for r in self.graph._rows(
            'SELECT id, name, note_text, pages FROM kg_notes WHERE id = ANY(%s)', ([n for n, _ in top],))}
        notes = [{
            'ref': f'N{i + 1}', 'id': nid, 'name': rows[nid][1], 'score': round(s, 2),
            'matched': sorted(set(why[nid])), 'course': self.note_course.get(nid),
            'pages': list(rows[nid][3] or []), 'text': rows[nid][2] or '',
        } for i, (nid, s) in enumerate(top)]
        return {
            'words': words, 'dropped': dropped,
            'rarity': {w: r for w, r in rarity.items()},
            'skills': [{'id': sid, 'name': name, 'boosted': sid in boosted} for sid, name in matched][:12],
            'candidates': len(ranked), 'below_cutoff': len([1 for _, s in ranked if s < floor]), 'cutoff': round(floor, 2),
            'notes': notes, 'ms': round((time.perf_counter() - t0) * 1000, 1),
            'index': {'notes': self.n, 'words': len(self.post), 'build_ms': self.build_ms},
        }


def build_prompt(question: str, notes: list[dict]) -> tuple[str, str]:
    if not notes:
        return SYSTEM_EMPTY, f'Question: {question}'
    parts = [f'[{n["ref"]}] {n["name"]}\n{n["text"][:NOTE_CHARS]}' for n in notes]
    return SYSTEM, 'Notes:\n\n' + '\n\n'.join(parts) + f'\n\nQuestion: {question}'


def check_citations(text: str, notes: list[dict]) -> dict[str, Any]:
    given = {n['ref'] for n in notes}
    cited = [f'N{m}' for m in CITE.findall(text or '')]
    uniq = list(dict.fromkeys(cited))
    return {'cited': [r for r in uniq if r in given], 'unknown': [r for r in uniq if r not in given],
            'not_cited': [r for r in sorted(given) if r not in uniq], 'count': len(cited)}


def ask(index: NoteIndex, door, question: str, *, k: int = 4, model: str | None = None,
        fake: bool | None = None, use_cache: bool = True, tracing=None) -> dict[str, Any]:
    """Runs the steps and returns the answer, the sources and the trace."""
    trace: list[dict[str, Any]] = []
    t_all = time.perf_counter()

    t0 = time.perf_counter()
    if tracing:
        with tracing.observe('ask.search', as_type='retriever', input={'question_chars': len(question)}) as obs:
            found = index.search(question, k=k)
            tracing.update(obs, output={'words': found['words'], 'notes': [n['id'] for n in found['notes']]})
    else:
        found = index.search(question, k=k)
    trace.append({'step': 'search', 'label': 'Find notes', 'ms': round((time.perf_counter() - t0) * 1000, 1),
                  'detail': {key: found[key] for key in ('words', 'dropped', 'rarity', 'skills', 'candidates',
                                                          'below_cutoff', 'cutoff', 'index')}})

    t0 = time.perf_counter()
    system, user = build_prompt(question, found['notes'])
    trace.append({'step': 'prompt', 'label': 'Build the prompt', 'ms': round((time.perf_counter() - t0) * 1000, 1),
                  'detail': {'notes_sent': [n['ref'] for n in found['notes']], 'chars': len(system) + len(user),
                             'only_notes': True}})

    call = door.complete_text(call_type='ask', system=system, user=user, model=model, use_cache=use_cache, fake=fake)
    trace.append({'step': 'model', 'label': 'Model answers', 'ms': call.latency_ms,
                  'detail': {'model': call.model, 'ok': call.ok, 'cached': call.cached, 'fake': call.fake,
                             'input_tokens': call.input_tokens, 'output_tokens': call.output_tokens,
                             'cost_usd': call.cost_usd, 'call_id': call.call_id, 'error': call.error}})

    t0 = time.perf_counter()
    cites = check_citations(call.text, found['notes'])
    trace.append({'step': 'check', 'label': 'Check citations', 'ms': round((time.perf_counter() - t0) * 1000, 1),
                  'detail': cites})

    for n in found['notes']:
        n['cited'] = n['ref'] in cites['cited']
    return {
        'ok': call.ok, 'question': question, 'answer': call.text, 'error': call.error,
        'grounded': bool(found['notes']), 'sources': found['notes'], 'citations': cites,
        'prompt': {'system': system, 'user': user}, 'trace': trace,
        'total_ms': round((time.perf_counter() - t_all) * 1000),
    }

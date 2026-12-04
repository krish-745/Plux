"""Insert the approved T215 candidates using the recorded local skill matches."""
import json
from pathlib import Path

from kg import release
from kg.gates import t230_answer_keys as overlay


def link(seed, rows, matches):
    ready = [r for r in rows if r['status'] == 'candidate']
    if set(matches) != {r['item_id'] for r in ready} or len(ready) != len(matches):
        raise ValueError('matches must cover each ready candidate exactly once')
    for graph in sorted({r['graph'] for r in ready}):
        tables = {name: release.read(graph, 'kg_' + name, seed) for name in
                  ('nodes', 'questions', 'answers', 'hints', 'edges', 'skills')}
        initial = {name: len(tables[name]) for name in ('nodes', 'questions', 'answers', 'hints', 'edges')}
        ids = {r['id'] for r in tables['nodes']}
        skills = {r['id'] for r in tables['skills']}
        for row in (r for r in ready if r['graph'] == graph):
            item, source = row['item_id'], row['question']
            skill = matches[item]
            if item in ids or skill not in skills or not row.get('receipt'):
                raise ValueError('duplicate item, missing skill or missing receipt')
            stem_id = item + '_stem' if source.get('stem_text') else None
            if stem_id and stem_id in ids:
                raise ValueError('duplicate stem')
            q = {'id': item, 'kind': 'question', 'format': source['format'],
                 'question_text': source['question_text'], 'source': row['source'],
                 'difficulty': None, 'stem_id': stem_id}
            stem = {'id': stem_id, 'kind': 'stem', 'format': None,
                    'question_text': source.get('stem_text'), 'source': None,
                    'difficulty': None, 'stem_id': None} if stem_id else None
            answer = {'question_id': item, 'options': row.get('options'),
                      'answer': row['answer'], 'solution': row['solution']}
            hints = {'question_id': item, 'nudge': row['nudge'], 'step': row['step']}
            if overlay.rejection(release, q, {'options': source.get('options')}, {}, stem, row):
                raise ValueError('candidate failed overlay validation')
            if release.g1(q, answer, stem):
                raise ValueError('candidate failed the serving shape gate')
            for node_id, kind in ((item, 'question'), *(([(stem_id, 'stem')] if stem_id else []))):
                tables['nodes'].append({'id': node_id, 'kind': kind, 'origin': 'internal', 'graph': graph})
                ids.add(node_id)
            tables['questions'].append(q)
            if stem:
                tables['questions'].append(stem)
            tables['answers'].append(answer)
            tables['hints'].append(hints)
            tables['edges'].append({'src': item, 'dst': skill, 'type': 'tests', 'w': 1.0})
        for name in ('nodes', 'questions', 'answers', 'hints', 'edges'):
            path = seed / graph / ('kg_' + name + '.json')
            original = path.read_text(encoding='utf-8').rstrip()
            if not original.endswith(']'):
                raise ValueError('expected a JSON array')
            additions = tables[name][initial[name]:]
            if additions:
                data = ',\n'.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in additions)
                prefix = original[:-1].rstrip()
                separator = ',\n' if initial[name] else '\n'
                path.write_text(prefix + separator + data + '\n]\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[2]
    rows = overlay.read_jsonl(root / 'kg/gates/t230_t215_new_candidates.jsonl')
    matches = json.loads((root / 'kg/gates/t230_t215_skill_matches.json').read_text(encoding='utf-8'))
    link(root / 'seed_data/kg', rows, matches)

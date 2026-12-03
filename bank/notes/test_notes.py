"""Validation tests for hand-written learning notes under bank/notes/."""
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
NOTES_DIR = Path(__file__).resolve().parent


def _load_skills(graph: str) -> set[str]:
    graphs = ('cs', 'common') if graph == 'cs' else (graph,)
    skills: set[str] = set()
    for g in graphs:
        rows = json.loads((ROOT / 'seed_data' / 'kg' / g / 'kg_skills.json').read_text(encoding='utf-8'))
        skills.update(row['id'] for row in rows)
    return skills


def _parse_note(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding='utf-8')
    assert text.startswith('---\n'), f'{path}: missing opening YAML front matter delimiter'
    parts = text.split('\n---\n', 1)
    assert len(parts) == 2, f'{path}: missing closing YAML front matter delimiter'
    meta = yaml.safe_load(parts[0][4:])
    assert isinstance(meta, dict), f'{path}: front matter must parse as a mapping'
    return meta, parts[1].strip()


def _word_count(body: str) -> int:
    return len(re.findall(r'\S+', body))


def test_notes_exist_and_counts():
    gate_notes = sorted((NOTES_DIR / 'gate_aptitude').glob('*.md'))
    ax_notes = sorted((NOTES_DIR / 'agent_experience').glob('*.md'))
    assert len(gate_notes) == 4
    assert len(ax_notes) == 5


def test_all_notes_valid():
    paths = sorted(NOTES_DIR.glob('*/*.md'))
    assert len(paths) >= 9  # every note folder is checked; new cards add notes
    seen_ids: set[str] = set()
    skill_cache = {graph: _load_skills(graph) for graph in ('cs', 'design', 'econ', 'me')}

    for path in paths:
        meta, body = _parse_note(path)
        for field in ('id', 'title', 'graph', 'covers', 'sources'):
            assert meta.get(field), f'{path}: missing or empty {field}'

        note_id = meta['id']
        assert re.fullmatch(r'note_[a-z0-9_]+', note_id), f'{path}: invalid snake_case id {note_id!r}'
        assert note_id not in seen_ids, f'duplicate id {note_id!r}'
        seen_ids.add(note_id)

        graph = meta['graph']
        assert graph in skill_cache, f'{path}: unexpected graph {graph!r}'
        if path.parent.name == 'gate_aptitude':
            assert graph == 'cs'
        elif path.parent.name == 'agent_experience':
            assert graph == 'design'

        covers = meta['covers']
        assert isinstance(covers, list) and 1 <= len(covers) <= 6, f'{path}: covers must have 1 to 6 entries'
        total_w = 0.0
        for entry in covers:
            skill = entry.get('skill')
            w = entry.get('w')
            assert skill in skill_cache[graph], f'{path}: unknown skill {skill!r} for graph {graph}'
            assert isinstance(w, (int, float)) and 0 < w <= 1.0, f'{path}: bad weight {w!r} on {skill}'
            total_w += w
        assert total_w <= 1.0 + 1e-9, f'{path}: cover weights sum to {total_w} > 1'

        sources = meta['sources']
        assert isinstance(sources, list) and len(sources) >= 1, f'{path}: needs at least one source'
        for src in sources:
            assert all(src.get(k) for k in ('title', 'url', 'licence')), f'{path}: incomplete source {src}'

        words = _word_count(body)
        assert 400 <= words <= 900, f'{path}: word count {words} outside [400, 900]'
        assert '## Worked example' in body, f'{path}: missing worked example section'
        assert '## Check yourself' in body, f'{path}: missing check-yourself section'

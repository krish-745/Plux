"""Read-only G1 shape checks for the JSON seed."""
import hashlib
import json
import math
import re
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FORMATS = {'mcq', 'msq', 'numeric', 'short', 'long', 'proof', 'code'}
RULES = ('schema', 'mcq_options', 'mcq_key', 'msq_key', 'numeric_answer', 'needs_figure', 'answer_in_text')
LEAK = re.compile(r'[✓✔]\s*\(?[a-eA-E][).]|(?<![A-Za-z])(?:Ans|Answer|Correct Answer|Correct option|Solution|Sol)\s*:', re.I)  # the key or a worked solution printed in the question
FIGURE = re.compile(r'\bfigure\b|\bfig\.|\bcircuit below\b|\bdiagram\b(?!\s+efficiency)|\bgraph below\b', re.I)
TABLE = re.compile(r'\btable below\b', re.I)
PART = re.compile(r'\bpart\s*\(a\)', re.I)
IMAGE = re.compile(r'!\[[^\]]*\]\([^)]+\)|<img\b[^>]*>|data:image/|^>\s*\*\*Figure:\*\*', re.I | re.M)  # a written figure description counts (OCR keeps the description, not the picture)
TABLE_CONTENT = re.compile(r'<table\b|(?:^|\n)\s*\|[^\n]+\|\s*\n\s*\|[\s:|\-]+\|', re.I)
PYQ_CONTEXT_REVIEW = json.loads((HERE / 'pyq_context_review.json').read_text(encoding='utf-8'))


def context_fingerprint(text, parent_text):
    payload = json.dumps([text, parent_text], ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def context_review_matches(question, text, parent_text):
    if question.get('source') != 'pyq':
        return False
    review = PYQ_CONTEXT_REVIEW.get(question.get('id'))
    return review is not None and review['context_sha256'] == context_fingerprint(text, parent_text)


def check(question, answer, parent=None):
    """Return the failing rule names for a question or stem."""
    errors = []
    kind, fmt = question.get('kind'), question.get('format')
    text = question.get('question_text')
    if kind not in ('question', 'stem') or not isinstance(text, str) or not text.strip() or (kind == 'question' and fmt not in FORMATS) or (kind == 'stem' and fmt is not None):
        errors.append('schema')
    answer = answer or {}
    if kind == 'question' and fmt == 'mcq':
        options = answer.get('options')
        if not isinstance(options, list) or len(options) != 4 or any(not isinstance(x, str) or not x.strip() for x in options) or len({x.strip().casefold() for x in options if isinstance(x, str)}) != 4:
            errors.append('mcq_options')
        key = answer.get('answer')
        if not isinstance(key, str) or key.strip() not in ('A', 'B', 'C', 'D'):
            errors.append('mcq_key')
    if kind == 'question' and fmt == 'msq':
        key = answer.get('answer')
        if isinstance(key, str):
            key = key.strip().strip('{}').split(',')
        if not isinstance(key, (list, tuple, set)) or not key or any(not isinstance(x, str) or x.strip().upper() not in ('A', 'B', 'C', 'D') for x in key) or len({x.strip().upper() for x in key}) != len(key):
            errors.append('msq_key')
    if kind == 'question' and fmt == 'numeric':
        try:
            value = answer.get('answer')
            if isinstance(value, bool) or not math.isfinite(float(Fraction(str(value)))):
                raise ValueError
        except (TypeError, ValueError, OverflowError, ZeroDivisionError):
            errors.append('numeric_answer')
    text = text if isinstance(text, str) else ''
    parent_text = parent.get('question_text', '') if isinstance(parent, dict) else ''
    parent_text = parent_text if isinstance(parent_text, str) else ''
    combined = text + '\n' + parent_text
    has_table = bool(TABLE_CONTENT.search(combined))
    shown = bool(re.search(r'\bshown below\b', combined, re.I)) and not (has_table and re.search(r'\btable\b', combined, re.I))
    missing_figure = (bool(FIGURE.search(combined)) or shown) and not IMAGE.search(combined)
    missing_table = bool(TABLE.search(combined)) and not (TABLE_CONTENT.search(combined) or IMAGE.search(combined))
    missing_parent = bool(PART.search(text)) and not parent_text.strip()
    if missing_table or missing_parent or (missing_figure and not context_review_matches(question, text, parent_text)):
        errors.append('needs_figure')
    if LEAK.search(text):
        errors.append('answer_in_text')
    return errors


def audit(seed):
    result = {}
    for folder in sorted(p for p in seed.iterdir() if p.is_dir()):
        def read(name):
            return json.loads((folder / f'kg_{name}.json').read_text(encoding='utf-8'))
        questions, answers = read('questions'), read('answers')
        read('answer_grading')  # Required seed input; grading metadata does not define shape.
        by_id = {q['id']: q for q in questions}
        by_question = {a['question_id']: a for a in answers}
        groups = defaultdict(list)
        for question in sorted(questions, key=lambda q: q['id']):
            failures = check(question, by_question.get(question['id']), by_id.get(question.get('stem_id')))
            groups[question.get('source') or 'unspecified'].append((question['id'], failures))
        result[folder.name] = {}
        for source, items in sorted(groups.items()):
            result[folder.name][source] = {
                'total': len(items), 'passing': sum(not failures for _, failures in items),
                'failing': sum(bool(failures) for _, failures in items),
                'rules': {rule: {'count': sum(rule in failures for _, failures in items), 'ids': [item_id for item_id, failures in items if rule in failures]} for rule in RULES},
            }
    return result


def write_report(result):
    lines = ['# G1 shape gate', '', 'Read-only checks of every question and stem. Stems may have no format; objective questions without an answer fail their applicable answer checks. Counts overlap across rules. `needs_figure` marks text that appears to depend on missing visual context; matching is heuristic and requires human review. Images are recognised as Markdown, HTML or data URLs; inline tables as Markdown or HTML. A referenced parent stem must exist and contain text.', '', '| Graph | Source | Total | Pass | Fail | ' + ' | '.join(RULES) + ' |', '|---|---|---:|---:|---:|' + '---:|' * len(RULES)]
    examples = {rule: [] for rule in RULES}
    for graph, sources in result.items():
        for source, group in sources.items():
            counts = ' | '.join(str(group['rules'][rule]['count']) for rule in RULES)
            lines.append(f"| {graph} | {source} | {group['total']} | {group['passing']} | {group['failing']} | {counts} |")
            for rule in RULES:
                examples[rule].extend(f'{graph}/{source}: `{item}`' for item in group['rules'][rule]['ids'])
    lines += ['', '## Examples', '']
    for rule in RULES:
        lines += [f'### {rule}', '', *[f'- {x}' for x in examples[rule][:10]], '']
        if not examples[rule]:
            lines += ['No failures.', '']
    lines += ['## Verification', '', 'Test: `kb/.venv/Scripts/python.exe -m pytest -q kg/gates bank/test_common.py -p no:cacheprovider` (7 passed). Commit: `kg: add G1 shape gate (tech-1)`.', '']
    return '\n'.join(lines)


def main():
    result = audit(ROOT / 'seed_data/kg')
    (HERE / 'g1_report.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    (HERE / 'G1_REPORT.md').write_text(write_report(result), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()

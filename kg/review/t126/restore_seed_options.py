"""Restore missing options from a packaged seed only when question provenance and answer match.

Connects to DATABASE_URL. Dry run by default; --write updates the connected database.
Run only against a disposable release-build database, never a live database.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'kb' / 'src'))
from kb.db import connect  # noqa: E402


def eligible(old_question, old_source, old_answer, current):
    """Restrict recovery to unstemmed source-backed questions with identical provenance."""
    if not current or not old_source or not current.get('has_answer'):
        return False
    if len(old_source.get('sha256') or '') != 64:
        return False
    if not old_answer.get('options') or current.get('options') or not current.get('question_text'):
        return False
    if current.get('source') in ('derived', 'generated') or current.get('stem_id'):
        return False
    if any(current.get(k) != old_question.get(k) for k in ('kind', 'source', 'format', 'question_text', 'stem_id')):
        return False
    if any(current.get(k) != old_source.get(k) for k in ('sha256', 'exam', 'year', 'number', 'marks', 'paper_marks')):
        return False
    return bool(current.get('answer')) and current['answer'] == old_answer.get('answer')


def candidates(conn, seed):
    from psycopg.rows import dict_row
    results = []
    with conn.cursor(row_factory=dict_row) as cur:
        for folder in sorted(seed.iterdir()):
            if not folder.is_dir() or not (folder / 'kg_answers.json').exists():
                continue
            read = lambda name: json.loads((folder / f'{name}.json').read_text(encoding='utf-8'))
            questions = {row['id']: row for row in read('kg_questions')}
            sources = {row['question_id']: row for row in read('kg_question_sources')}
            cur.execute("""SELECT q.id,q.kind,q.source,q.format,q.question_text,q.stem_id,
              d.sha256,s.exam,s.year,s.number,s.marks,s.paper_marks,
              a.question_id AS has_answer,a.answer,a.options
              FROM kg_questions q JOIN kg_nodes n ON n.id=q.id
              LEFT JOIN kg_question_sources s ON s.question_id=q.id
              LEFT JOIN documents d ON d.id=s.document_id
              LEFT JOIN kg_answers a ON a.question_id=q.id WHERE n.graph=%s""", (folder.name,))
            current = {row['id']: row for row in cur.fetchall()}
            for answer in read('kg_answers'):
                qid = answer['question_id']
                if eligible(questions.get(qid, {}), sources.get(qid), answer, current.get(qid)):
                    results.append((qid, answer['answer'], answer['options']))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=Path, default=ROOT / 'seed_data' / 'kg')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    with connect() as conn:
        rows = candidates(conn, args.seed)
        if args.write:
            for qid, answer, options in rows:
                result = conn.execute("""UPDATE kg_answers SET options=%s WHERE question_id=%s AND answer=%s
                                         AND COALESCE(cardinality(options), 0)=0""", (options, qid, answer))
                if result.rowcount != 1:
                    raise RuntimeError('An answer changed during restoration; transaction rolled back')
            conn.commit()
    print(f"{'Restored' if args.write else 'Eligible'} option rows: {len(rows)}")


if __name__ == '__main__':
    main()

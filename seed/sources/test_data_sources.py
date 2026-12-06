"""data/sources.csv: shape, hashes, dates and anonymity. Run: python -m pytest seed/sources/test_data_sources.py"""
import csv, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROWS = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'sources.csv'), encoding='utf-8')))


def test_ids_unique_and_fields_filled():
    assert len({r['source_id'] for r in ROWS}) == len(ROWS)
    for r in ROWS:
        for c in ('title', 'kind', 'retrieved', 'sha256', 'locator', 'licence', 'access', 'used_for'):
            assert r[c].strip() and r[c] != 'unknown', (r['source_id'], c)


def test_hash_and_date_formats():
    for r in ROWS:
        assert re.fullmatch(r'[0-9a-f]{64}', r['sha256']) or r['sha256'] == 'not on file', r['source_id']
        assert re.fullmatch(r'\d{4}-\d\d-\d\d(\.\.\d{4}-\d\d-\d\d)?', r['retrieved']) or r['retrieved'] == 'pending signature', r['source_id']
        assert int(r['rows_in_seed']) > 0, r['source_id']


def test_no_institute_identity():
    text = open(os.path.join(ROOT, 'data', 'sources.csv'), encoding='utf-8').read()
    assert not re.search(r'\bIIT\b|iitp|@\w+\.\w+', text)
    for r in ROWS:
        if r['kind'] == 'institute':
            assert r['locator'] in ('https://<ACADEMIC_CELL>.<INSTITUTE>.ac.in/', 'https://<INSTITUTE>.ac.in/'), r['source_id']


def test_kinds_dates_and_locators():
    import datetime
    assert {r['kind'] for r in ROWS} <= {'external', 'institute', 'generated', 'authored'}
    today = datetime.date(2026, 12, 6)
    for r in ROWS:
        for d in r['retrieved'].split('..'):
            assert datetime.date.fromisoformat(d) <= today, (r['source_id'], d)
        if r['kind'] in ('generated', 'authored') and r['source_id'].startswith(('SRC-GEN', 'SRC-AUTH')):
            assert r['locator'].startswith(('prototype/seed_data/generators/', 'kg/')), r['source_id']
        if r['kind'] == 'external' and not r['source_id'].startswith('SRC-RULES'):
            assert r['locator'].startswith('http'), r['source_id']


def test_licences_clean():
    for r in ROWS:
        assert r['licence'] != 'unknown' and 'unknown' not in r['access'], r['source_id']
        assert not re.search(r'\bCC BY', r['licence']) or r['licence'].startswith(('CC BY 4.0 (README', 'GNU FDL or CC BY-SA')), r['source_id']


def test_ordinance_row_is_single():
    ids = {r['source_id'] for r in ROWS}
    assert 'SRC-RULES-O' in ids and not ids & {f'SRC-RULES-{k}' for k in 'GINPR'}


def test_generator_files_are_committed_where_locators_point():
    import subprocess
    for r in ROWS:
        if r['locator'].startswith('prototype/seed_data/generators/'):
            out = subprocess.run(['git', 'ls-files', r['locator']], cwd=ROOT, capture_output=True, text=True).stdout
            assert out.strip(), r['source_id']


def test_no_invented_urls_or_duplicate_sources():
    assert not [r['source_id'] for r in ROWS if r['locator'] in ('https://youtube.com/video',)]
    hashes = [r['sha256'] for r in ROWS if r['kind'] == 'external']  # the two UPSC MCQ families legitimately share one key file
    assert len(hashes) == len(set(hashes)), 'two external rows share one hash: probably the same source twice'
    assert all(r['section_or_page'].strip() for r in ROWS)

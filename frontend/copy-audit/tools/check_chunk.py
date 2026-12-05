#!/usr/bin/env python3
"""Check one chunk's audit output against its input.
Usage: python3 check_chunk.py C01      (reads chunks/C01.jsonl and out/C01.jsonl)
       python3 check_chunk.py --all     (every chunk that has an out file)
Exit 1 on any error."""
import importlib.util, json, re, sys, os

HERE = '/tmp/copyaudit'
spec = importlib.util.spec_from_file_location('cl', '/Users/chaitanya/funda-interiit/scripts/copy-lint.py')
cl = importlib.util.module_from_spec(spec); spec.loader.exec_module(cl)

TYPES = {'ui', 'plux', 'lesson', 'data', 'student', 'dev', 'code'}
VERDICTS = {'keep', 'fix', 'flag'}
EXPR = re.compile(r'\$\{(?:[^{}]|\{[^{}]*\})*\}')
SLOT = re.compile(r'\{[a-z_]+\}')


def for_lint(text):
    t = EXPR.sub('{x}', text)
    return t


def nums(text):
    return re.findall(r'\d+(?:\.\d+)?', re.sub(r'\{[^}]*\}', '', for_lint(text)))


def lint_errs(row, text):
    item = {'moment': row.get('moment'), 'text': for_lint(text), 'fixed': nums(row['before'])}
    errs, _ = cl.check(item)
    if row['type'] in ('lesson', 'data', 'student'):
        errs = [e for e in errs if 'dash' in e or 'banned' in e or (row['type'] == 'student' and 'words' in e)]
    return errs


def check(cid):
    src = [json.loads(l) for l in open(f'{HERE}/chunks/{cid}.jsonl')]
    path = f'{HERE}/out/{cid}.jsonl'
    if not os.path.exists(path):
        return [f'{cid}: no out file'], {}
    out, errs = {}, []
    for n, l in enumerate(open(path), 1):
        if not l.strip():
            continue
        try:
            r = json.loads(l)
        except Exception as e:
            errs.append(f'{cid} line {n}: not JSON ({e})'); continue
        out[r.get('id')] = r
    stats = {'keep': 0, 'fix': 0, 'flag': 0}
    for s in src:
        r = out.get(s['id'])
        if r is None:
            errs.append(f"{s['id']}: missing row"); continue
        if r.get('before') != s['text']:
            errs.append(f"{s['id']}: before does not match the input text"); continue
        if r.get('type') not in TYPES:
            errs.append(f"{s['id']}: bad type {r.get('type')!r}"); continue
        v = r.get('verdict')
        if v not in VERDICTS:
            errs.append(f"{s['id']}: bad verdict {v!r}"); continue
        stats[v] += 1
        shown = r['type'] in ('ui', 'plux', 'lesson', 'data', 'student')
        if shown and r['type'] in ('ui', 'plux', 'lesson') and r.get('moment') not in cl.MOMENTS:
            errs.append(f"{s['id']}: type {r['type']} needs a moment from {sorted(cl.MOMENTS)}"); continue
        if v == 'fix':
            a = r.get('after')
            if not isinstance(a, str) or not a.strip() or a == s['text']:
                errs.append(f"{s['id']}: fix needs a different, non-empty after"); continue
            if sorted(EXPR.findall(a)) != sorted(EXPR.findall(s['text'])):
                errs.append(f"{s['id']}: after changes the ${{...}} expressions"); continue
            if sorted(SLOT.findall(EXPR.sub('', a))) != sorted(SLOT.findall(EXPR.sub('', s['text']))):
                errs.append(f"{s['id']}: after changes the {{slot}}s"); continue
            if s['kind'] == 'jsx' and re.search(r'[{}<>]', a) and not re.search(r'[{}<>]', s['text']):
                errs.append(f"{s['id']}: jsx text gained braces or angle brackets"); continue
            new_nums = set(nums(a)) - set(nums(s['text']))
            if new_nums:
                errs.append(f"{s['id']}: after adds numbers {sorted(new_nums)}"); continue
            if shown and r['type'] != 'data' or r['type'] == 'data':
                for e in lint_errs(r, a) if shown else []:
                    errs.append(f"{s['id']}: after fails copy-lint: {e}")
        elif v == 'keep' and shown:
            le = lint_errs(r, s['text']) if r.get('moment') or r['type'] in ('data', 'student') else []
            for e in le:
                errs.append(f"{s['id']}: kept but fails copy-lint (fix or flag it): {e}")
        elif v == 'flag':
            if not r.get('why'):
                errs.append(f"{s['id']}: flag needs a why")
    extra = set(out) - {s['id'] for s in src}
    if extra:
        errs.append(f'{cid}: unknown ids {sorted(extra)[:5]}')
    return errs, stats


if __name__ == '__main__':
    ids = sys.argv[1:]
    if ids == ['--all']:
        ids = sorted(f[:-6] for f in os.listdir(f'{HERE}/out') if f.endswith('.jsonl'))
    bad = 0
    for cid in ids:
        errs, stats = check(cid)
        for e in errs[:40]:
            print(e)
        if len(errs) > 40:
            print(f'... {len(errs) - 40} more')
        print(f'{cid}: {"FAIL" if errs else "PASS"} ({len(errs)} errors) {stats}')
        bad += bool(errs)
    sys.exit(1 if bad else 0)

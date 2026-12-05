import json, sys
# Usage: python3 dump.py C01 C02 ...  -> compact list of fix and flag rows
for c in sys.argv[1:]:
    src = {json.loads(l)['id']: json.loads(l) for l in open(f'/tmp/copyaudit/chunks/{c}.jsonl')}
    for l in open(f'/tmp/copyaudit/out/{c}.jsonl'):
        r = json.loads(l)
        if r['verdict'] == 'keep':
            continue
        s = src[r['id']]
        f = s['file'].split('/')[-1]
        print(f"{r['id']} {r['verdict'][:2]} {r['type'][:3]}/{(r.get('moment') or '-')[:5]} {f}:{s['line']} | {r['before']} => {r.get('after') or ''} | {r.get('why') or ''}")

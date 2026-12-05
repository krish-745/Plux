import json, collections
d = json.load(open('/tmp/copyaudit/strings.json'))
by = collections.OrderedDict()
for o in sorted(d, key=lambda o: (o['file'], o['line'])):
    by.setdefault(o['file'], []).append(o)
chunks, cur = [], []
for f, rows in by.items():
    if cur and len(cur) + len(rows) > 260:
        chunks.append(cur); cur = []
    while len(rows) > 260:
        chunks.append(rows[:250]); rows = rows[250:]
    cur += rows
if cur:
    chunks.append(cur)
for i, c in enumerate(chunks, 1):
    with open(f'/tmp/copyaudit/chunks/C{i:02d}.jsonl', 'w') as fh:
        for j, o in enumerate(c, 1):
            o['id'] = f'C{i:02d}-{j:03d}'
            fh.write(json.dumps(o, ensure_ascii=False) + '\n')
print(len(chunks), [len(c) for c in chunks])
for i, c in enumerate(chunks, 1):
    print(f'C{i:02d}', sorted({o["file"].replace("src/", "") for o in c})[:3], '...')

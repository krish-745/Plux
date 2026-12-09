"""Builds the shareable review package.

    python3 build/package.py            # from deck/: rebuild deck, export PDF, render review images, zip
    python3 build/package.py --no-zip   # same, but only refresh review/ (fast loop after edits)

Layout written next to deck/ (in the package root):
    review/index.html      annotation tool (open in a browser, no server needed)
    review/slides/*.jpg    one image per slide, rendered from the PDF
and, unless --no-zip, ../Plux_deck_package.zip containing deck/, review/, skills/, HANDOFF.md.
"""
import html, json, os, re, shutil, subprocess, sys

os.environ.setdefault('PYTHONUTF8', '1')  # Windows: child scripts print and read UTF-8
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

DECK = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ROOT = os.path.dirname(DECK)
REVIEW = os.path.join(ROOT, 'review')


def run(cmd, **kw):
    print('·', ' '.join(cmd) if isinstance(cmd, list) else cmd)
    subprocess.run(cmd, check=True, **kw)


def slide_meta():
    s = open(os.path.join(DECK, 'deck.html'), encoding='utf-8').read()
    out = []
    for m in re.finditer(r'<section class="slide([^"]*)" data-n="([^"]+)"[^>]*>(.*?)</section>', s, re.S):
        cls, n, body = m.groups()
        t = re.search(r'<h1>(.*?)</h1>', body, re.S)
        title = html.unescape(re.sub(r'<[^>]+>', ' ', t.group(1))).strip() if t else ''
        if not title:  # statement slides: use the biggest display text
            d = re.search(r'class="display"[^>]*>(.*?)</div>', body, re.S)
            title = html.unescape(re.sub(r'<[^>]+>', ' ', d.group(1))).strip() if d else ''
        out.append({'n': n, 'title': re.sub(r'\s+', ' ', title), 'appx': n.startswith('A')})
    return out


def main():
    zip_it = '--no-zip' not in sys.argv
    run([sys.executable, os.path.join(DECK, 'build', 'build.py')])
    run([shutil.which('zsh') or shutil.which('bash') or 'bash', os.path.join(DECK, 'build', 'export.sh')])  # bash on Windows (Git Bash)
    meta = slide_meta()
    shots = os.path.join(REVIEW, 'slides')
    shutil.rmtree(shots, ignore_errors=True); os.makedirs(shots)
    run(['pdftoppm', '-r', '80', '-jpeg', '-jpegopt', 'quality=85', os.path.join(DECK, 'Plux_5709.pdf'), os.path.join(shots, 's')])
    files = sorted(os.listdir(shots))
    assert len(files) == len(meta), f'{len(files)} images vs {len(meta)} slides'
    for f, m in zip(files, meta):
        m['img'] = 'slides/' + f
    tpl = open(os.path.join(DECK, 'build', 'review_template.html'), encoding='utf-8').read()
    fb = []
    fdir = os.path.join(ROOT, 'feedback')
    if os.path.isdir(fdir):
        for f in sorted(os.listdir(fdir)):
            if f.endswith('.json'):
                try:
                    o = json.load(open(os.path.join(fdir, f), encoding='utf-8'))
                    if o.get('tool') == 'plux-deck-review': fb.append(o)
                except Exception as e:
                    print('skip feedback', f, e)
    try:
        sha = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=DECK, capture_output=True, text=True).stdout.strip()
    except Exception:
        sha = ''
    build = f'deck build {sha}' if sha else 'local build'
    page = tpl.replace('__SLIDES__', json.dumps(meta, ensure_ascii=False)).replace('__FEEDBACK__', json.dumps(fb, ensure_ascii=False)).replace('__BUILD__', build)
    open(os.path.join(REVIEW, 'index.html'), 'w', encoding='utf-8').write(page)
    print(f'feedback embedded from {len(fb)} reviewer file(s)')
    print(f'review/ ready: {len(meta)} slides')
    if zip_it:
        # the package folder (holding deck/, review/, skills/, HANDOFF.md) is zipped with its folder name
        if not os.path.exists(os.path.join(ROOT, 'HANDOFF.md')):
            sys.exit('not inside a package folder (no HANDOFF.md next to deck/); use --no-zip')
        parent, name = os.path.dirname(ROOT), os.path.basename(ROOT)
        z = os.path.join(parent, name + '.zip')
        if os.path.exists(z): os.remove(z)
        items = [f'{name}/{p}' for p in ['START_HERE.html', 'HANDOFF.md', 'deck', 'review', 'skills'] if os.path.exists(os.path.join(ROOT, p))]
        run(['zip', '-qr', z] + items + ['-x', '*/__pycache__/*', '*.DS_Store', '*/deck_overview.png'], cwd=parent)
        print('zip:', z, f'{os.path.getsize(z) / 1e6:.1f} MB')

if __name__ == '__main__':
    main()

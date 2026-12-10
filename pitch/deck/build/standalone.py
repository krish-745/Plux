"""Packs deck.html and every file it uses into one HTML file that works anywhere, offline.

    python build/standalone.py        # from deck/, after build.py: writes Plux_5709.html

An image used once is embedded where it is used. One used on many slides is stored once and put in place by a small script.
"""
import base64, collections, json, mimetypes, os, re

DECK = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(DECK, 'Plux_5709.html')
MIME = {'.woff2': 'font/woff2', '.webp': 'image/webp', '.svg': 'image/svg+xml'}   # Windows may not know these


def read(path):
    return open(os.path.join(DECK, path), encoding='utf-8').read()


def data_uri(path):
    ext = os.path.splitext(path)[1]
    raw = base64.b64encode(open(os.path.join(DECK, path), 'rb').read()).decode()
    tail = '#' + path if ext == '.svg' else ''   # pet.js finds the mascot by the end of its src
    return f'data:{MIME.get(ext) or mimetypes.types_map[ext]};base64,{raw}{tail}'


def css(m):
    path = m[1]
    def url(u):
        ref = u[2]
        if ref.startswith(('data:', '#', '%23')): return u[0]
        return f'url("{data_uri(os.path.normpath(os.path.join(os.path.dirname(path), ref)))}")'
    text = re.sub(r'''url\((["']?)(data:.*?|[^"')]+)\1\)''', url, read(path))
    assert '</style' not in text, path
    return f'<style>\n{text}\n</style>'


def js(m):
    text = read(m[1])
    assert '</script' not in text, m[1]
    return f'<script>\n{text}\n</script>'


def main():
    page = read('deck.html')
    IMG = r'\b(src|href)="(assets/[^"]+\.(?:png|webp|svg|jpe?g|gif))"'
    uses = collections.Counter(p for _, p in re.findall(IMG, page))
    shared = [p for p, n in uses.items() if n > 1]
    first_js = '<script src="assets/'
    assert first_js in page
    fill = ('<script>(() => { const D = ' + json.dumps([data_uri(p) for p in shared]) + ';\n'
            "for (const a of ['src', 'href']) document.querySelectorAll(`[data-emb-${a}]`).forEach((e) => {"
            ' e.setAttribute(a, D[e.getAttribute(`data-emb-${a}`)]); e.removeAttribute(`data-emb-${a}`); }); })();</script>')
    page = page.replace(first_js, '@@FILL@@' + first_js, 1)
    page = re.sub(IMG, lambda m: f'data-emb-{m[1]}="{shared.index(m[2])}"' if m[2] in shared else f'{m[1]}="{data_uri(m[2])}"', page)
    page = re.sub(r'<link rel="stylesheet" href="([^"]+)">', css, page)
    page = re.sub(r'<script src="([^"]+)"></script>', js, page)
    page = page.replace('@@FILL@@', fill, 1)
    left = re.findall(r'''(?:(?<![\w-])(?:src|href|poster|srcset)=["']|url\(["']?)(?!data:|#|%23)[^"')]{1,80}''', page)
    left = [x for x in left if '${' not in x]
    if left: raise SystemExit(f'still points outside the file: {left[:10]}')
    open(OUT, 'w', encoding='utf-8', newline='\n').write(page)
    print(f'{OUT}: {os.path.getsize(OUT) / 1e6:.1f} MB, {len(uses)} images embedded')


if __name__ == '__main__':
    main()

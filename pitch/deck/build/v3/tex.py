"""LaTeX on slides. tex(r'p = c + (1-c)\,\sigma(z)') returns KaTeX HTML, rendered at build time (no runtime JS).
Rendered strings are cached in tex_cache.json (committed), so a build without Node still has every formula that was
rendered once. On a cache miss with no Node/KaTeX available, it falls back to the TeX source in monospace.
Set KATEX_JS to a katex.js path (default: deck/node_modules/katex, else node's own 'katex'; npm i katex@0.16.11). Styles: assets/v3/katex.css."""
import json, os, subprocess, html
_here = os.path.dirname(__file__)
_CACHE_F = os.path.join(_here, 'tex_cache.json')
try: _cache = json.load(open(_CACHE_F, encoding='utf-8'))
except Exception: _cache = {}
_KATEX = os.environ.get('KATEX_JS') or (lambda p: p if os.path.isdir(p) else 'katex')(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'node_modules', 'katex'))
_dirty = False


def _render(src, display):
    js = ("const k=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
          "process.stdout.write(k.renderToString(s,{displayMode:process.argv[2]==='1',throwOnError:true,output:'html',strict:false}))})")
    r = subprocess.run(['node', '-e', js, _KATEX, '1' if display else '0'], input=src.encode(), capture_output=True, timeout=30)
    if r.returncode: raise RuntimeError(r.stderr.decode()[:300])
    return r.stdout.decode()


def tex(src, display=False, cls=''):
    global _dirty
    key = ('D|' if display else 'I|') + src
    if key not in _cache:
        try:
            _cache[key] = _render(src, display); _dirty = True
        except Exception as e:
            import sys; print(f'tex: fallback for {src[:40]!r}: {e}', file=sys.stderr)
            return f'<code class="tex-fallback">{html.escape(src)}</code>'
    out = _cache[key]
    if _dirty: save()
    return f'<span class="tx {cls}">{out}</span>' if cls else out


def save():
    global _dirty
    json.dump(_cache, open(_CACHE_F, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True); _dirty = False

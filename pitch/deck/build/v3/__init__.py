"""v3 redesign lanes. Each lane is build/v3/<lane>.py (one fork owns one lane) with any of:
BODIES {final title: html}, TITLES {final title: new title}, CLS {title: extra classes}, TRACK {title: nav track},
AFTER {title: [{'title','body','track','cls','appx'}]} to insert slides, SKIP {titles to drop}.
Its CSS lives in assets/v3/<lane>.css and is linked automatically. Keys are the title as it shows today."""
import glob, importlib, os, json
BODIES, TITLES, CLS, TRACK, AFTER, SKIP = {}, {}, {}, {}, {}, set()
_here = os.path.dirname(__file__)
for f in sorted(glob.glob(os.path.join(_here, '[a-z]*.py'))):
    try: m = importlib.import_module('v3.' + os.path.basename(f)[:-3])
    except Exception as e:  # a lane mid-edit must not break the other lanes' builds
        import sys; print(f'v3: skipped {os.path.basename(f)}: {type(e).__name__}: {e}', file=sys.stderr); continue
    for name, d in (('BODIES', BODIES), ('TITLES', TITLES), ('CLS', CLS), ('TRACK', TRACK), ('AFTER', AFTER)):
        d.update(getattr(m, name, {}))
    SKIP |= set(getattr(m, 'SKIP', ()))
CSS = ''.join(f'<link rel="stylesheet" href="assets/v3/{os.path.basename(c)}">'
              for c in sorted(glob.glob(os.path.join(_here, '..', '..', 'assets', 'v3', '*.css'))) if not c.endswith('tokens.css'))
# ?only=7 or ?only=A2 (comma list ok) shows just those slides, edge to edge: used by build/shot.py
ONLY = '''<script>(function(){const q=new URLSearchParams(location.search).get('only');if(!q)return;const keep=new Set(q.split(','));
document.querySelectorAll('section.slide').forEach(s=>{if(!keep.has(s.dataset.n))s.remove();});
document.documentElement.classList.add('only');})();</script>
<style>html.only,html.only body{margin:0;padding:0;background:#000}html.only .slide{margin:0!important}</style>'''

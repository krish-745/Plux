"""Builds pitch/deck/deck_v2.html: the team's current slides (pulled from deck.html by number) with new v2 slides slotted in.
Run from anywhere: python -I pitch/deck_v2/build_v2.py   (run pitch/deck/build/build.py first if the team deck changed)
New slides live in pitch/deck_v2/new/*.py, each defining SLIDES = {key: dict(title=..., body=..., cls=..., notes=...)}.
The output sits in pitch/deck/ so every assets/ path and ../figures/ path resolves."""
import importlib.util, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.join(HERE, '..', 'deck')
SRC = os.path.join(DECK, 'deck.html')
OUT = os.environ.get('DECK_V2_OUT') or os.path.join(DECK, 'deck_v2.html')

# The order of the v2 talk. ('o', '<n>') pulls the team slide numbered n; ('n', '<key>') a new v2 slide; ('appx', ...) appendix.
PLAN = [
    ('o', '1'),                 # title
    ('n', 'ceo_problem'),       # CEO: one line
    ('o', '2'), ('o', '3'),     # students, survey 64 of 92
    ('n', 'paper_survey'),      # graph-paper survey chart: pattern interrupt
    ('o', '4'),                 # what they use instead
    ('n', 'paper_competition'), # who else, table
    ('o', '5'),                 # section opener
    ('n', 'ceo_promise'),       # CEO: the promise
    ('o', '6'), ('o', '7'), ('o', '8'),   # plan speeds, Today, proof lapse
    ('n', 'bento_hero'),        # dark bento keynote
    ('o', '9'), ('o', '10'),    # transcript, graph
    ('n', 'paper_kg'),          # knowledge graph with weights, paper
    ('o', '11'),                # data quality
    ('n', 'dense_dq'),          # dense data-quality pipeline
    ('o', '12'),                # mastery rule
    ('n', 'ceo_proof'),         # CEO: the big proof number
    ('o', '13'), ('o', '14'), ('o', '15'),  # mastery evidence, arena, iterations
    ('o', '16'),                # planner
    ('n', 'paper_plan'),        # plan on the field
    ('o', '17'), ('o', '18'),   # adobe cases, agent
    ('n', 'arch_overview'), ('n', 'arch_zoom1'), ('n', 'arch_zoom2'),
    ('n', 'paper_grounded'), ('n', 'paper_guard'),
    ('o', '19'),                # engineering
    ('n', 'bento_proof'),       # dark bento of numbers
    ('o', '20'),                # where it breaks
    ('n', 'ceo_close'),         # CEO close
    ('o', '21'), ('o', '22'),   # appendix openers
    ('appx', 'new'),            # new dense appendix slides first
    ('appx', 'orig'),           # then every team appendix slide
]

def load_new():
    out = {}
    d = os.path.join(HERE, 'new')
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith('.py'): continue
        spec = importlib.util.spec_from_file_location(f[:-3], os.path.join(d, f))
        m = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(m)
            out.update(getattr(m, 'SLIDES', {}))
        except Exception as e:
            print(f'WARN {f}: {e}', file=sys.stderr)
    return out

doc = open(SRC, encoding='utf-8').read()
head, rest = doc.split('<body>', 1)
first, last = rest.index('<section '), rest.rindex('</section>') + len('</section>')
pre, body, post = rest[:first], rest[first:last], rest[last:]
orig = {}
for s in re.findall(r'<section .*?</section>', body, flags=re.S):
    n = re.search(r'data-n="([^"]+)"', s).group(1)
    orig.setdefault(n, s)
NEW = load_new()

def new_section(key, n, appx=False):
    s = NEW.get(key)
    if not s:
        return (f'<section class="slide era-now v2 v2-todo" data-n="{n}"><header class="head"><h1>TODO: {key}</h1></header>'
                f'<div class="body"></div></section>')
    t = f'<header class="head"><h1>{s["title"]}</h1></header>' if s.get('title') else ''
    era = 'now' if appx else s.get('era', 'now')
    foot = '<footer class="foot"><span class="mark">{<b>plux</b>}' + (f'<small>{n}</small>' if appx else '') + '</span></footer>'
    return f'<section class="slide era-{era} v2 {s.get("cls", "")}" data-n="{n}" data-key="{key}">{t}<div class="body">{s["body"]}</div>{foot}</section>'

out, k, a = [], 0, 0
for kind, key in PLAN:
    if kind == 'o':
        if key in orig:
            k += 1; out.append(re.sub(r'data-n="[^"]+"', f'data-n="{k}"', orig[key], count=1))
        else: print(f'WARN no team slide {key}', file=sys.stderr)
    elif kind == 'n':
        k += 1; out.append(new_section(key, str(k)))
    elif key == 'new':
        for nk in sorted(x for x in NEW if x.startswith('ap_')):
            a += 1; out.append(new_section(nk, f'V{a}', appx=True))
    else:
        out += [s for n, s in orig.items() if n.startswith('A')]

css = '<link rel="stylesheet" href="../deck_v2/v2.css">'
html = head.replace('</head>', css + '</head>') if '</head>' in head else head + css
open(OUT, 'w', encoding='utf-8').write(html + '<body>' + pre + ''.join(out) + post)
todo = [key for kind, key in PLAN if kind == 'n' and key not in NEW]
print(f'{len(out)} slides ({k} main, {a} new appendix) -> {os.path.abspath(OUT)}; missing new: {todo}')

"""Recolour a team report figure (SVG from pdftocairo) for the dark deck.

Structure, layout and text are untouched; only colours change:
  neutrals invert (white -> glass tile, ink -> paper),
  report series map to deck tokens (s1/acc -> amber, s2 -> blue, s3 -> warm grey, s4 -> pistachio, stop -> salmon),
  pastel tints of a series become the same tint over the dark tile,
  dark role inks become light role inks.
Usage: python3 remap.py in.svg out.svg
"""
import re, sys

def hx(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def mix(a, b, t): return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))

G = hx('#221e19')   # glass tile over the walnut ground
P = hx('#f4f1ec')   # paper
# report base -> deck token
BASES = {
    'D9874A': 'D8A25E', 'C2611A': 'D8A25E', 'EDA461': 'D8A25E',  # s1, acc: amber
    '5A82BD': '5A9BE6', '2F66B8': '5A9BE6',                      # s2 model: the one blue
    'B0568C': '8A8784', '9A6FB0': '8A8784',                      # s3: warm grey
    '3F9B74': 'BED599', '5E9440': 'BED599',                      # s4 check/proven: pistachio
    'C04A2C': 'F0A08C',                                          # stop: salmon
    'F9F2AE': 'F9F2AE',                                          # sticky note
    'C9742A': 'D8A25E',
}
BASES = {hx(k): hx(v) for k, v in BASES.items()}
WHITE, BLACK = (1, 1, 1), (0, 0, 0)

def fit(c, b, other):
    # c ~= other*(1-a) + b*a  -> least squares a
    num = sum((c[i] - other[i]) * (b[i] - other[i]) for i in range(3))
    den = sum((b[i] - other[i]) ** 2 for i in range(3)) or 1e-9
    a = max(0.0, min(1.0, num / den))
    m = mix(other, b, a)
    return a, sum((c[i] - m[i]) ** 2 for i in range(3)) ** 0.5

def remap(c):
    sat = max(c) - min(c)
    if sat < 0.07:                                   # neutral: invert lightness onto tile..paper
        L = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        t = (1 - L) ** 0.8
        return mix(G, P, t)
    best = None
    for b, tok in BASES.items():
        for other, kind in ((WHITE, 'tint'), (BLACK, 'ink')):
            a, e = fit(c, b, other)
            if best is None or e < best[0]:
                best = (e, b, tok, a, kind)
    e, b, tok, a, kind = best
    if kind == 'tint':
        if a > 0.85:
            return tok                                 # the strong series colour itself
        return mix(G, tok, a * 0.95)                   # pastel card -> same tint over the dark tile
    # darker than the base: a role ink, used for text on that role's card -> light ink
    if a > 0.8:
        return tok
    return mix(tok, P, 0.55)

def fmt(c): return 'rgb(%.3f%%,%.3f%%,%.3f%%)' % tuple(v * 100 for v in c)

def main(src, dst):
    s = open(src).read()
    cache = {}
    def sub(m):
        key = m.group(0)
        if key not in cache:
            c = tuple(float(x) / 100 for x in m.groups())
            cache[key] = fmt(remap(c))
        return cache[key]
    s = re.sub(r'rgb\(\s*([\d.]+)%\s*,\s*([\d.]+)%\s*,\s*([\d.]+)%\s*\)', sub, s)
    open(dst, 'w').write(s)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

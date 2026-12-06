"""Convert the Plux icon set (frontend/src/base/icons/*.svg, 24-unit grid, 2.5 stroke, round caps) into plain TikZ paths.
Paths are parsed to absolute coordinates, arcs become cubic Beziers, and y is flipped (y' = 24 - y), so the result needs no
svg library and draws the same in any TikZ. Writes one \\plIcon@<name> per icon.
Usage: python3 svg2tikz.py <svg dir> <out .tex>"""
import sys, os, re, math
import xml.etree.ElementTree as ET

src, out = sys.argv[1], sys.argv[2]
NS = '{http://www.w3.org/2000/svg}'
TOK = re.compile(r'[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?')

def f(v): return ('%.3f' % v).rstrip('0').rstrip('.')
def P(x, y): return f'({f(x)},{f(24 - y)})'

def arc_to_beziers(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    if rx == 0 or ry == 0: return [('L', x2, y2)]
    phi = math.radians(phi); c, s = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = c * dx + s * dy, -s * dx + c * dy
    rx, ry = abs(rx), abs(ry)
    lam = x1p**2 / rx**2 + y1p**2 / ry**2
    if lam > 1: rx *= math.sqrt(lam); ry *= math.sqrt(lam)
    num = rx*rx*ry*ry - rx*rx*y1p*y1p - ry*ry*x1p*x1p
    den = rx*rx*y1p*y1p + ry*ry*x1p*x1p
    co = math.sqrt(max(0, num / den)) if den else 0
    if fa == fs: co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx, cy = c * cxp - s * cyp + (x1 + x2) / 2, s * cxp + c * cyp + (y1 + y2) / 2
    def ang(ux, uy, vx, vy):
        a = math.atan2(ux*vy - uy*vx, ux*vx + uy*vy); return a
    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0: dt -= 2 * math.pi
    elif fs and dt < 0: dt += 2 * math.pi
    n = max(1, int(math.ceil(abs(dt) / (math.pi / 2))))
    d = dt / n; k = 4 / 3 * math.tan(d / 4)
    segs = []
    for i in range(n):
        a1, a2 = t1 + i * d, t1 + (i + 1) * d
        p1 = (math.cos(a1) - k * math.sin(a1), math.sin(a1) + k * math.cos(a1))
        p2 = (math.cos(a2) + k * math.sin(a2), math.sin(a2) - k * math.cos(a2))
        p3 = (math.cos(a2), math.sin(a2))
        pts = []
        for (ux, uy) in (p1, p2, p3):
            ux, uy = ux * rx, uy * ry
            pts.append((c * ux - s * uy + cx, s * ux + c * uy + cy))
        segs.append(('C', *pts[0], *pts[1], *pts[2]))
    return segs

def path_to_tikz(d):
    toks = TOK.findall(d); i = 0; out = []
    x = y = sx = sy = 0.0; cmd = None; lc = None; lq = None
    def num():
        nonlocal i; v = float(toks[i]); i += 1; return v
    while i < len(toks):
        if re.match(r'[A-Za-z]', toks[i]): cmd = toks[i]; i += 1
        elif cmd in ('M',): cmd = 'L'
        elif cmd == 'm': cmd = 'l'
        rel = cmd.islower(); C = cmd.upper()
        if C == 'Z':
            out.append('-- cycle'); x, y = sx, sy; lc = lq = None; continue
        if C == 'M':
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            x, y = sx, sy = nx, ny; out.append(P(x, y)); lc = lq = None
            cmd = 'l' if rel else 'L'; continue
        if C == 'L':
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            x, y = nx, ny; out.append('-- ' + P(x, y)); lc = lq = None
        elif C == 'H':
            nx = num(); x = nx + x if rel else nx; out.append('-- ' + P(x, y)); lc = lq = None
        elif C == 'V':
            ny = num(); y = ny + y if rel else ny; out.append('-- ' + P(x, y)); lc = lq = None
        elif C in ('C', 'S'):
            if C == 'C':
                x1, y1 = num(), num()
                if rel: x1 += x; y1 += y
            else:
                x1, y1 = (2 * x - lc[0], 2 * y - lc[1]) if lc else (x, y)
            x2, y2, nx, ny = num(), num(), num(), num()
            if rel: x2 += x; y2 += y; nx += x; ny += y
            out.append(f'.. controls {P(x1, y1)} and {P(x2, y2)} .. {P(nx, ny)}')
            lc = (x2, y2); lq = None; x, y = nx, ny
        elif C in ('Q', 'T'):
            if C == 'Q':
                qx, qy = num(), num()
                if rel: qx += x; qy += y
            else:
                qx, qy = (2 * x - lq[0], 2 * y - lq[1]) if lq else (x, y)
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            c1 = (x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y)); c2 = (nx + 2 / 3 * (qx - nx), ny + 2 / 3 * (qy - ny))
            out.append(f'.. controls {P(*c1)} and {P(*c2)} .. {P(nx, ny)}')
            lq = (qx, qy); lc = None; x, y = nx, ny
        elif C == 'A':
            rx, ry, ph, fa, fs, nx, ny = num(), num(), num(), num(), num(), num(), num()
            if rel: nx += x; ny += y
            for sg in arc_to_beziers(x, y, rx, ry, ph, int(fa), int(fs), nx, ny):
                if sg[0] == 'L': out.append('-- ' + P(sg[1], sg[2]))
                else: out.append(f'.. controls {P(sg[1], sg[2])} and {P(sg[3], sg[4])} .. {P(sg[5], sg[6])}')
            x, y = nx, ny; lc = lq = None
    return ' '.join(out)

def walk(el, inh, cmds):
    a = dict(inh)
    for k in ('fill', 'stroke', 'stroke-width'):
        if k in el.attrib: a[k] = el.attrib[k]
    tag = el.tag.replace(NS, '')
    filled = a.get('fill', 'none') != 'none'
    stroked = a.get('stroke', 'none') != 'none'
    op = '\\filldraw' if (filled and stroked) else ('\\fill' if filled else '\\draw')
    style = f"line width={float(a.get('stroke-width', '2.5'))}\\plU" if stroked else ''
    if tag == 'path':
        cmds.append(f'{op}[{style}] {path_to_tikz(el.attrib["d"])};')
    elif tag == 'circle':
        cmds.append(f"{op}[{style}] {P(float(el.attrib['cx']), float(el.attrib['cy']))} circle ({el.attrib['r']});")
    elif tag == 'ellipse':
        cmds.append(f"{op}[{style}] {P(float(el.attrib['cx']), float(el.attrib['cy']))} ellipse ({el.attrib['rx']} and {el.attrib['ry']});")
    elif tag == 'rect':
        x, y, w, h = (float(el.attrib.get(k, 0)) for k in ('x', 'y', 'width', 'height'))
        cmds.append(f"{op}[{style},rounded corners={el.attrib.get('rx', '0')}\\plV] {P(x, y)} rectangle {P(x + w, y + h)};")
    elif tag == 'line':
        cmds.append(f"{op}[{style}] {P(float(el.attrib['x1']), float(el.attrib['y1']))} -- {P(float(el.attrib['x2']), float(el.attrib['y2']))};")
    for ch in el: walk(ch, a, cmds)

lines = ['% Generated from frontend/src/base/icons/*.svg (origin/v2-final-demo). Do not edit by hand.',
         '% The Plux icon set: outline, 24-unit grid, stroke 2.5, round caps and joins (frontend/icons.yaml). y is up.']
names = []
for fn in sorted(os.listdir(src)):
    if not fn.endswith('.svg'): continue
    root = ET.parse(os.path.join(src, fn)).getroot()
    inh = {k: root.attrib[k] for k in ('fill', 'stroke', 'stroke-width') if k in root.attrib}
    cmds = []
    for ch in root: walk(ch, inh, cmds)
    names.append(fn[:-4])
    lines.append(f'\\expandafter\\def\\csname plIcon@{fn[:-4]}\\endcsname{{' + ''.join(cmds) + '}')
lines.append('% icon names: ' + ' '.join(names))
open(out, 'w').write('\n'.join(lines) + '\n')
print(len(names), 'icons')

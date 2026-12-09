"""Drawing helpers for the Plux multi-sheet architecture SVG (Garuda-style: white sheets, dark-green ink,
filled cards with icon badges, column headers, Overview/Back buttons, :target sheet switching)."""
import re
import textwrap
from html import escape
from pathlib import Path

INK, MUTED, RULE, BTN = "#083D26", "#456358", "#A6C7B7", "#F1F7F3"
BLUE, GREEN, GREEN2, PURPLE, YELLOW, LIME, ORANGE, SALMON, MINT = (
    "#83CFEA", "#A6E3BC", "#8FDCAE", "#D3B9FF", "#F9D447", "#BAFA15", "#FFB52E", "#FF9981", "#E8F6EE")
CODE_BG, CODE_INK, CODE_DIM = "#0E2A1D", "#DDF5E6", "#8FC2A6"
MONO = "ui-monospace, 'Cascadia Code', Consolas, 'SF Mono', monospace"

ICON_DIR = Path(__file__).parent / "icons"
BRANDS = {"python": "#3776AB", "fastapi": "#009688", "nextdotjs": "#000000", "react": "#149ECA",
          "typescript": "#3178C6", "postgresql": "#4169E1", "docker": "#2496ED", "openai": "#000000",
          "onnx": "#005CED", "huggingface": "#E8A800", "sqlite": "#003B57", "pydantic": "#E92063",
          "webassembly": "#654FF0", "pytorch": "#EE4C2C", "numpy": "#013243", "googlechrome": "#4285F4"}

# simple stroke glyphs on a 24x24 grid (drawn, not logos)
GLYPHS = {
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/>',
    "shield": '<path d="M12 2.5l8 3v6c0 5-3.4 8.8-8 10.5C7.4 20.3 4 16.5 4 11.5v-6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "db": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>',
    "mic": '<rect x="9" y="2.5" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0014 0M12 18v3.5"/>',
    "speaker": '<path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16.5 8.5a5 5 0 010 7M19 6a8.5 8.5 0 010 12"/>',
    "doc": '<path d="M6 2.5h8l4 4v15H6z"/><path d="M14 2.5v4h4M9 12h6M9 16h6"/>',
    "graph": '<circle cx="5" cy="6" r="2.5"/><circle cx="19" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M7 7.5l3.8 8.3M17 7.5l-3.8 8.3M7.5 6h9"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 3"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7.5a4 4 0 018 0V11"/>',
    "bolt": '<path d="M13 2.5L4.5 14H11l-1 7.5L19.5 10H13z"/>',
    "chat": '<path d="M4 4.5h16v11H9l-5 4z"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.8 2.8L16.5 9"/>',
    "spark": '<path d="M12 2.5l2.4 7.1 7.1 2.4-7.1 2.4L12 21.5l-2.4-7.1L2.5 12l7.1-2.4z"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="16" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "quote": '<path d="M6 7h5v5c0 3-2 5-4.5 6M14 7h5v5c0 3-2 5-4.5 6"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    "refresh": '<path d="M20 12a8 8 0 11-2.6-5.9"/><path d="M20 4v5h-5"/>',
    "brain": '<path d="M9 4a3 3 0 00-3 3 3 3 0 00-2 5 3 3 0 002 5 3 3 0 006 1V5a2 2 0 00-3-1zM15 4a3 3 0 013 3 3 3 0 012 5 3 3 0 01-2 5 3 3 0 01-6 1"/>',
    "filter": '<path d="M3.5 4.5h17l-6.5 8v6l-4 2v-8z"/>',
    "gauge": '<path d="M4 17a8 8 0 1116 0"/><path d="M12 17l4-6"/>',
    "scan": '<path d="M3 8V4h4M17 4h4v4M21 16v4h-4M7 20H3v-4M7 12h10"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>',
    "route": '<circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/><path d="M8.5 18H15a3 3 0 000-6H9a3 3 0 010-6h6.5"/>',
    "tool": '<path d="M14.5 5.5a4 4 0 00-5 5L3.5 16.5l4 4 6-6a4 4 0 005-5l-2.5 2.5-3-1-1-3z"/>',
    "eye": '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
}


def _brand_path(name):
    s = (ICON_DIR / f"{name}.svg").read_text(encoding="utf-8")
    return re.search(r'<path d="([^"]+)"', s).group(1)


class Sheet:
    def __init__(self):
        self.o = []

    def add(self, s):
        self.o.append(s)

    # ---------- text ----------
    def text(self, x, y, s, size=16, weight=400, fill=INK, anchor="start", family=None, ls=None, italic=False):
        f = f' font-family="{family}"' if family else ""
        l = f' letter-spacing="{ls}"' if ls else ""
        it = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
                 f'text-anchor="{anchor}"{f}{l}{it}>{escape(s)}</text>')

    @staticmethod
    def wrap(s, width, size, mono=False):
        per = max(6, int(width / (size * (0.61 if mono else 0.53))))
        out = []
        for chunk in s.split("\n"):
            out += textwrap.wrap(chunk, per, break_long_words=False, break_on_hyphens=False) or [""]
        return out

    def para(self, x, y, s, width, size=16, weight=400, fill=INK, lh=1.32, mono=False):
        lines = self.wrap(s, width, size, mono)
        for i, ln in enumerate(lines):
            self.text(x, y + i * size * lh, ln, size, weight, fill, family=MONO if mono else None)
        return y + len(lines) * size * lh

    # ---------- shapes ----------
    def rect(self, x, y, w, h, fill="#FFFFFF", stroke=INK, rx=12, sw=1.25, dash=None, opacity=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        op = f' fill-opacity="{opacity}"' if opacity is not None else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"{op} '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def icon(self, name, x, y, size=28, color=INK):
        """Draw icon `name` with its top-left at x, y."""
        if name.startswith("t:"):  # monogram badge
            self.text(x + size / 2, y + size * 0.68, name[2:], size * 0.5, 800, color, "middle")
            return
        if name in GLYPHS:
            sc = size / 24
            self.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({sc:.3f})" fill="none" stroke="{color}" '
                     f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{GLYPHS[name]}</g>')
            return
        sc = size / 24
        self.add(f'<path transform="translate({x:.1f} {y:.1f}) scale({sc:.3f})" fill="{BRANDS.get(name, INK)}" '
                 f'd="{_brand_path(name)}"/>')

    def badge(self, name, x, y, s=40):
        self.rect(x, y, s, s, "#FFFFFF", INK, rx=10)
        self.icon(name, x + s * 0.18, y + s * 0.18, s * 0.64)

    # ---------- cards ----------
    def card(self, x, y, w, title, body="", fill=GREEN, h=None, icon=None, link=None, tsize=20, bsize=16,
             dash=None, mono_body=False, tag=None):
        tl = self.wrap(title, w - 30 - (34 if icon else 0), tsize)
        bl = self.wrap(body, w - 28, bsize, mono_body) if body else []
        need = 22 + len(tl) * tsize * 1.25 + (8 if bl else 0) + len(bl) * bsize * 1.32 + 16
        h = h or max(96, need)
        if link:
            self.add(f'<a class="jump" href="#{link}">')
        self.rect(x, y, w, h, fill, INK, rx=12, dash=dash)
        ty = y + 33
        for ln in tl:
            self.text(x + 14, ty, ln, tsize, 600)
            ty += tsize * 1.25
        by = ty + 2 + (bsize * 0.15)
        for ln in bl:
            self.text(x + 14, by, ln, bsize, 400, family=MONO if mono_body else None)
            by += bsize * 1.32
        if tag:
            tw = len(tag) * 7.2 + 14
            self.rect(x + 14, y + h - 30, tw, 20, "#FFFFFF", INK, rx=6, sw=1)
            self.text(x + 14 + tw / 2, y + h - 15.5, tag, 11.5, 700, INK, "middle", ls=0.6)
        if link:
            self.rect(x + w - 32, y + h - 32, 22, 22, "none", INK, rx=6)
            self.add(f'<path d="M{x + w - 25:.1f} {y + h - 17:.1f} L{x + w - 17:.1f} {y + h - 25:.1f} M{x + w - 23.5:.1f} '
                     f'{y + h - 25:.1f} L{x + w - 17:.1f} {y + h - 25:.1f} L{x + w - 17:.1f} {y + h - 18.5:.1f}" '
                     f'fill="none" stroke="{INK}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
        if icon:
            self.badge(icon, x + w - 54, y - 20)
        if link:
            self.add('</a>')
        return (x, y, w, h)

    def code(self, x, y, w, title, lines, size=13.5, h=None, hi=()):
        lh = size * 1.42
        h = h or 48 + len(lines) * lh + 14
        self.rect(x, y, w, h, CODE_BG, INK, rx=12)
        self.text(x + 16, y + 28, title, 14, 700, LIME, ls=1.0)
        cy = y + 54
        for i, ln in enumerate(lines):
            col = LIME if i in hi else (CODE_DIM if ln.strip().startswith("--") else CODE_INK)
            self.add(f'<text x="{x + 16:.1f}" y="{cy:.1f}" font-size="{size}" fill="{col}" font-family="{MONO}" '
                     f'xml:space="preserve">{escape(ln)}</text>')
            cy += lh
        return (x, y, w, h)

    def entity(self, x, y, w, name, cols, fill=YELLOW, note=None, link=None, size=13.5):
        """ER table: header band + one row per column. cols: (name, type, flag) flag in PK FK UQ IX ''."""
        rh = size * 1.62
        h = 40 + len(cols) * rh + 10 + (22 if note else 0)
        if link:
            self.add(f'<a class="jump" href="#{link}">')
        self.rect(x, y, w, h, "#FFFFFF", INK, rx=10)
        self.add(f'<path d="M{x} {y + 38} V{y + 10} Q{x} {y} {x + 10} {y} H{x + w - 10} Q{x + w} {y} {x + w} {y + 10} '
                 f'V{y + 38} Z" fill="{fill}" stroke="{INK}" stroke-width="1.25"/>')
        self.text(x + 12, y + 26, name, 15.5, 700, family=MONO)
        cy = y + 38 + rh - 3
        for cn, ct, fl in cols:
            if fl:
                fc = {"PK": ORANGE, "FK": BLUE, "UQ": PURPLE, "IX": GREEN, "GEN": LIME}.get(fl, GREEN)
                self.rect(x + 9, cy - size + 1, 30, size + 3, fc, INK, rx=4, sw=0.8)
                self.text(x + 24, cy - 0.5, fl, 9.5, 700, INK, "middle")
            self.text(x + 46, cy, cn, size, 600, family=MONO)
            self.text(x + w - 10, cy, ct, size - 1.5, 400, MUTED, "end", family=MONO)
            cy += rh
        if note:
            self.text(x + 12, cy + 4, note, 12, 400, MUTED, italic=True)
        if link:
            self.add('</a>')
        return (x, y, w, h)

    # ---------- connectors ----------
    def route(self, pts, color=INK, dash=False, head=True, r=10, sw=2.45, label=None, lpos=None, lanchor="middle"):
        d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        for i in range(1, len(pts) - 1):
            (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
            def toward(ax, ay, bx, by, dist):
                L = max(abs(bx - ax), abs(by - ay)) or 1
                k = min(dist, L / 2) / L
                return ax + (bx - ax) * k, ay + (by - ay) * k
            px, py = toward(x1, y1, x0, y0, r)
            qx, qy = toward(x1, y1, x2, y2, r)
            d += f" L{px:.1f} {py:.1f} Q{x1:.1f} {y1:.1f} {qx:.1f} {qy:.1f}"
        d += f" L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"
        da = ' stroke-dasharray="7 6"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round"{da}/>')
        if head:
            (ax, ay), (bx, by) = pts[-2], pts[-1]
            if abs(bx - ax) >= abs(by - ay):
                s = 1 if bx > ax else -1
                hd = f"M{bx - 6.8 * s:.1f} {by + 4.2:.1f} L{bx:.1f} {by:.1f} L{bx - 6.8 * s:.1f} {by - 4.2:.1f}"
            else:
                s = 1 if by > ay else -1
                hd = f"M{bx + 4.2:.1f} {by - 6.8 * s:.1f} L{bx:.1f} {by:.1f} L{bx - 4.2:.1f} {by - 6.8 * s:.1f}"
            self.add(f'<path d="{hd}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" '
                     f'stroke-linejoin="round"/>')
        if label:
            lx, ly = lpos
            w = len(label) * 7.3 + 14
            ax = lx - w / 2 if lanchor == "middle" else (lx if lanchor == "start" else lx - w)
            self.rect(ax, ly - 15, w, 22, "#FFFFFF", RULE, rx=6, sw=1)
            self.text(ax + w / 2, ly + 0.5, label, 12.5, 600, MUTED, "middle")

    def dot(self, x, y):
        self.add(f'<circle cx="{x}" cy="{y}" r="4" fill="{INK}"/>')

    # ---------- sheet chrome ----------
    def header(self, num, title, icon, sub=None, back="overview"):
        self.rect(60, 40, 72, 72, "#FFFFFF", INK, rx=18)
        self.icon(icon, 74, 54, 44)
        self.text(152, 66, f"{num:02d}", 18, 700, MUTED, ls=1.5)
        self.text(152, 104, title, 36, 700)
        if sub:
            self.text(152, 134, sub, 16, 400, MUTED)
        self.add('<a class="jump" href="#overview">')
        self.rect(1480, 49, 175, 46, BTN, RULE, rx=12)
        self.text(1567.5, 78.5, "Overview", 18, 600, anchor="middle")
        self.add('</a><a class="jump back" href="#' + back + '">')
        self.rect(1677, 49, 183, 46, BTN, RULE, rx=12)
        self.text(1768.5, 78.5, "← Back", 18, 600, anchor="middle")
        self.add('</a>')

    def columns(self, names, y=173.5, x0=60, pitch=264, w=222):
        for i, n in enumerate(names):
            if not n:
                continue
            x = x0 + i * pitch
            self.text(x, y, n.upper(), 14, 700, MUTED, ls=1.3)
            self.add(f'<line x1="{x}" y1="{y + 12}" x2="{x + w}" y2="{y + 12}" stroke="{RULE}" stroke-width="1.25"/>')

    def footnote(self, s, y=1040):
        self.text(60, y, s, 14, 400, MUTED)

    def zone(self, x, y, w, h, fill, label=None):
        self.rect(x, y, w, h, fill, "none", rx=16, sw=0, opacity=0.35)
        if label:
            self.text(x + 16, y + 26, label.upper(), 13, 700, MUTED, ls=1.3)

    def svg(self):
        return "\n".join(self.o)


COLX = [60 + 264 * i for i in range(7)]
CW = 222

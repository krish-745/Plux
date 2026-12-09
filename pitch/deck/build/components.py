"""Deck components v2: the product's own materials on a 1920x1080 stage.

Materials (from the product frontend, values lifted not imitated):
  desk    walnut-black ground with ASCII toner grain   (look-desk.css, DeskGround.tsx)
  glass   lit top rim + warm translucent fill + frost   (screens-a.css .navp-bar, agent.css .cht-dock)
  chalk   2px chalk strokes on a board, crisp           (board-clean.css)  -> mechanism
  solid   flat desk-up tile, numerals in ink            -> evidence
  amber   the one thing that is now (brand #d8a25e); pistachio #bed599 = proven

Old -> new is the product's "Develop" move: what was true dithers into toner, what is true now is in ink.

API (all return HTML strings):
  glass(inner, cls='', style='')                 glass tile (same as tile(..., 'glass'))
  oldnew(old, new, old_label='Before', new_label='Now', note='', vertical=False, style='')
        two panes: the old one dithered + struck, a chalk arrow, the new one lit amber-rimmed.
        `old` / `new` may be plain text (rendered as display lines) or any HTML.
  swap(old, new)                                  inline "old -> new" for a line of text or a table cell
  cardflip(name, h=300, label_old='', label_new='')  chalk card -> colour card (assets/cards/chalk|skills/<name>.webp)
  cardpair(name, h=300)                           the two cards overlapped, chalk peeking behind colour (compact)
  mascot(h=220, cls='', style='', glow=True)      Plux mascot with its warm floor glow. cls: 'host' (bottom-right
                                                  on the stage), 'peek' (rises from a tile's bottom edge), 'center'
  chip(text, kind='')                             product chip. kind: '' | 'on' (amber) | 'ok' (pistachio) | 'old' (struck)
  statrow(items, h=420)                           appendix stat strip: [(num, caption, cls?)], fixed-height tiles,
                                                  vertically centred (fixes tall empty stat tiles)
  shot(src, label='', note='', crop='top left', zoom=1.0, style='')
                                                  product window with a 2x capture; falls back to the labelled slot if
                                                  the file is missing. crop = CSS object-position, zoom > 1 crops in.
  ck_svg(w, h, body)                              chalkboard <svg>; then ck_node / ck_line / ck_arrow / ck_label inside
  ck_node(x, y, w, h, text, kind='ck', sub='')    kind: 'ck' chalk | 'ck-lit' proven | 'ck-mark' amber | 'ck-soft'
  ck_line(x1, y1, x2, y2, kind='ck-soft', arrow=True)
  ck_label(x, y, text, anchor='middle', kind='ckl')
"""
import html as _h, os as _os

_DECK = _os.path.join(_os.path.dirname(__file__), '..')


def glass(inner, cls='', style=''):
    return f'<div class="tile glass {cls}" style="{style}">{inner}</div>'


def _pane(content):
    if '<' in content:
        return content
    return f'<div class="on-line">{content}</div>'


def oldnew(old, new, old_label='Before', new_label='Now', note='', vertical=False, style=''):
    d = 'col' if vertical else 'row'
    arrow = ('<div class="on-arrow"><svg viewBox="0 0 80 40"><path d="M4 20 H70 M56 8 L72 20 L56 32" /></svg></div>'
             if not vertical else
             '<div class="on-arrow v"><svg viewBox="0 0 40 60"><path d="M20 4 V52 M8 40 L20 54 L32 40" /></svg></div>')
    n = f'<div class="on-note">{note}</div>' if note else ''
    return (f'<div class="oldnew {d}" style="{style}">'
            f'<div class="on-pane old"><div class="on-k">{old_label}</div>{_pane(old)}</div>{arrow}'
            f'<div class="on-pane new"><div class="on-k">{new_label}</div>{_pane(new)}{n}</div></div>')


def swap(old, new):
    return f'<span class="swap"><s>{old}</s><span class="sw-ar">→</span><b>{new}</b></span>'


def cardflip(name, h=300, label_old='', label_new=''):
    lo = f'<div class="cf-cap">{label_old}</div>' if label_old else ''
    ln = f'<div class="cf-cap on">{label_new}</div>' if label_new else ''
    return (f'<div class="cardflip">'
            f'<figure class="cf-old"><img class="chalk" src="assets/cards/chalk/{name}.webp" style="height:{h}px" alt="">{lo}</figure>'
            f'<div class="on-arrow"><svg viewBox="0 0 80 40"><path d="M4 20 H70 M56 8 L72 20 L56 32" /></svg></div>'
            f'<figure class="cf-new"><img class="creature" src="assets/cards/skills/{name}.webp" style="height:{h}px" alt="">{ln}</figure>'
            f'</div>')


def cardpair(name, h=300):
    return (f'<div class="cardpair" style="height:{h}px">'
            f'<img class="chalk back" src="assets/cards/chalk/{name}.webp" style="height:{h * 0.92:.0f}px" alt="">'
            f'<img class="creature front" src="assets/cards/skills/{name}.webp" style="height:{h}px" alt=""></div>')


def mascot(h=220, cls='', style='', glow=True):
    g = ' glow' if glow else ''
    return (f'<div class="mascot {cls}{g}" style="--mh:{h}px;{style}">'
            f'<img src="assets/brand/mascot.svg" alt="Plux"></div>')


def chip(text, kind=''):
    return f'<span class="chip {kind}">{text}</span>'


def statrow(items, h=420):
    out = []
    for it in items:
        num, cap = it[0], it[1]
        cls = it[2] if len(it) > 2 else ''
        out.append(f'<div class="tile glass st" style="height:{h}px"><div class="big {cls}">{num}</div>'
                   f'<div class="cap">{cap}</div></div>')
    return f'<div class="statrow">{"".join(out)}</div>'


def _frame_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return 2880, 1800


def shot(src, label='', note='', crop='top left', zoom=1.0, style='', box=None, video=None):
    """Product window. src = a 2x capture under assets/shots/.
    box=(x0, y0, x1, y1) in capture pixels: the region that must be fully visible; the rest of the
    capture fills around it (no letterboxing, no distortion). If assets/shots/<video>.mp4 exists
    (video defaults to the capture's name without _crop/_poster), the window plays it as a silent loop
    and the PDF shows <video>_poster.png (or the still capture)."""
    path = _os.path.join(_DECK, src)
    bar = '<div class="bar"><i></i><i></i><i></i><span class="url">plux</span></div>'
    if src and _os.path.exists(path):  # never cut the UI: always show the whole capture (box/crop/zoom ignored)
        iw, ih = _frame_size(path)
        stem = _os.path.splitext(_os.path.basename(src))[0]
        vname = video or stem.replace('_crop', '').replace('_poster', '')
        vdir = _os.path.dirname(src)
        mp4, webm = f'{vdir}/{vname}.mp4', f'{vdir}/{vname}.webm'
        poster = f'{vdir}/{vname}_poster.png'
        still = poster if _os.path.exists(_os.path.join(_DECK, poster)) else src
        alt = _h.escape(label)
        if _os.path.exists(_os.path.join(_DECK, mp4)):
            srcs = (f'<source src="{webm}" type="video/webm">' if _os.path.exists(_os.path.join(_DECK, webm)) else '') + f'<source src="{mp4}" type="video/mp4">'
            media = (f'<video class="shot live" autoplay muted loop playsinline preload="auto" poster="{still}" aria-label="{alt}">{srcs}</video>'
                     f'<img class="shot still print-only" src="{still}" alt="{alt}">')
        else:
            media = f'<img class="shot still" src="{still}" alt="{alt}">'
        return f'<div class="win full" style="{style}"><div class="pane full" style="aspect-ratio:{iw} / {ih}">{media}</div></div>'
    if src and _os.path.exists(path):
        z = f'transform:scale({zoom});transform-origin:{crop};' if zoom != 1 else ''
        body = f'<div class="pane"><img class="shot" src="{src}" style="object-position:{crop};{z}" alt="{_h.escape(label)}"></div>'
    else:
        body = f'<div class="slot"><b>{label}</b><span>{note}</span></div>'
    return f'<div class="win" style="{style}">{body}</div>'  # bezel only, no title bar (matches the product capture frame)


# ── chalk diagram kit ──
def ck_svg(w, h, body, cls=''):
    return (f'<svg class="chalkboard {cls}" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet">'
            f'<defs><marker id="ckarr" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="12" markerHeight="12" orient="auto-start-reverse">'
            f'<path d="M1 1 L11 6 L1 11" class="ck-head"/></marker>'
            f'<marker id="ckarr-amber" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="12" markerHeight="12" orient="auto-start-reverse">'
            f'<path d="M1 1 L11 6 L1 11" class="ck-head amber"/></marker></defs>{body}</svg>')


def ck_node(x, y, w, h, text, kind='ck', sub=''):
    ty = y + h / 2 + (9 if not sub else -4)
    s = f'<text class="ckl" x="{x + w / 2}" y="{y + h / 2 + 26}" text-anchor="middle">{sub}</text>' if sub else ''
    return (f'<rect class="{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/>'
            f'<text class="ckt" x="{x + w / 2}" y="{ty}" text-anchor="middle">{text}</text>{s}')


def ck_line(x1, y1, x2, y2, kind='ck-soft', arrow=True):
    m = (' marker-end="url(#ckarr-amber)"' if 'mark' in kind else ' marker-end="url(#ckarr)"') if arrow else ''
    return f'<path class="{kind} ck-path" d="M{x1} {y1} L{x2} {y2}"{m}/>'


def ck_label(x, y, text, anchor='middle', kind='ckl'):
    return f'<text class="{kind}" x="{x}" y="{y}" text-anchor="{anchor}">{text}</text>'


def fig(name, style=''):
    """A team report figure, recoloured for the deck (assets/figs/<name>.svg, built by build/figs_src).

    Same structure, layout, chart type and order as the report; only colour and scale change.
    Size it by width so 10 pt report text lands at >= 22 px: one-column figures (~87 mm) need >= 545 px,
    full-width figures (~178 mm) need >= 1110 px.
    """
    return (f'<img class="teamfig" src="assets/figs/{name}.svg" alt="" '
            f'style="display:block;margin:auto;max-width:100%;max-height:100%;object-fit:contain;{style}">')

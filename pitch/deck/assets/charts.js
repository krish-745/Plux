/* Tiny static SVG chart kit for the deck. Plux is amber; every baseline is a warm grey.
   Every chart is direct-labelled, so colour never carries identity alone (dataviz rule).
   Usage: <div class="chart" data-kind="hbar" data-spec='{...}'></div> → rendered on load. */
(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const C = { us: '#d8a25e', blue: '#5a9be6', g1: '#8a8784', g2: '#5f5d5a', g3: '#46443f', ink: '#f4f1ec' };
  const el = (tag, attrs = {}, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (parent) parent.appendChild(n);
    return n;
  };
  const txt = (p, x, y, s, cls, anchor = 'start', extra = {}) => { const t = el('text', { x, y, class: cls, 'text-anchor': anchor, ...extra }, p); t.textContent = s; return t; };
  const fmt = (v, d) => (d == null ? String(v) : Number(v).toFixed(d));
  const col = (s) => C[s] || s || C.g2;
  /* A bar anchored to its baseline, rounded only at the data end (dataviz mark spec). dir: 'right' | 'up' */
  const bar = (p, x, y, w, h, r, fill, dir = 'right') => {
    r = Math.max(0, Math.min(r, dir === 'right' ? w / 2 : h / 2, dir === 'right' ? h / 2 : w / 2));
    const d = dir === 'right'
      ? `M${x} ${y} H${x + w - r} Q${x + w} ${y} ${x + w} ${y + r} V${y + h - r} Q${x + w} ${y + h} ${x + w - r} ${y + h} H${x} Z`
      : `M${x} ${y + h} V${y + r} Q${x} ${y} ${x + r} ${y} H${x + w - r} Q${x + w} ${y} ${x + w} ${y + r} V${y + h} Z`;
    return el('path', { d, fill }, p);
  };
  const SURF = 'rgb(24 19 15)'; // the glass tile's apparent colour, for the 2px ring on overlapping marks

  /* The desk's toner grain (DeskGround.tsx), painted once in Allo's own glyphs and shared by every slide. */
  function toner(ink = '#f6f0e4', seed = 1.7) {
    const RAMP = ' .·:-=+*', TILE = 256, CW = 8, CH = 12, c = document.createElement('canvas');
    c.width = c.height = TILE * 2; const g = c.getContext('2d'); if (!g) return;
    g.scale(2, 2); g.font = '600 10px Allo, ui-sans-serif, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = ink;
    const t = (2 * Math.PI) / TILE;
    for (let y = 0; y < TILE; y += CH) for (let x = 0; x < TILE; x += CW) {
      const v = 0.5 + 0.22 * Math.sin(t * (x + 2 * y) + seed) + 0.16 * Math.sin(t * 3 * (x - y) + seed * 2) + 0.1 * Math.sin(t * 5 * x + Math.sin(t * 2 * y) * 2);
      const h = Math.sin((x * 12.9898 + y * 78.233 + seed) * 43758.5453);
      const d = Math.min(1, Math.max(0, v * 0.8 + (h - Math.floor(h)) * 0.35 - 0.12));
      const ch = RAMP[Math.floor(d * (RAMP.length - 1))]; if (ch === ' ') continue;
      g.globalAlpha = 0.05 + d * 0.11; g.fillText(ch, x + CW / 2, y + CH / 2);
    }
    document.documentElement.style.setProperty('--toner', `url(${c.toDataURL('image/png')})`);
  }

  /* Ranked horizontal bars. spec: {rows:[{label,value,color?,us?}], max?, dec?, unit?, better?:'higher'|'lower'} */
  function hbar(box, s) {
    const W = box.clientWidth, H = box.clientHeight, svg = el('svg', { class: 'chart', viewBox: `0 0 ${W} ${H}` }, box);
    const labW = s.labelW || 320, valW = 150, n = s.rows.length, gap = s.gap || 18;
    const bh = Math.min(s.barH || 56, (H - gap * (n - 1)) / n);
    const max = s.max || Math.max(...s.rows.map(r => r.value)) * 1.0;
    const min = s.min || 0;
    const plotW = W - labW - valW;
    s.rows.forEach((r, i) => {
      const y = i * (bh + gap), w = Math.max(4, ((r.value - min) / (max - min)) * plotW);
      const fill = r.us ? C.us : col(r.color || (s.rows.length > 4 ? 'g2' : 'g1'));
      txt(svg, labW - 24, y + bh / 2 + 8, r.label, 'lbl' + (r.us ? ' us' : ''), 'end', { style: r.us ? '' : 'fill: rgb(244 241 236 / .72)' });
      bar(svg, labW, y, w, bh, 6, fill, 'right');
      txt(svg, labW + w + 18, y + bh / 2 + 8, fmt(r.value, s.dec) + (s.unit || ''), 'val' + (r.us ? ' us' : ''));
    });
  }

  /* Lines over x. spec: {x:[..], series:[{name,values,color?,us?,dash?}], y:{min,max,ticks,dec,unit}, xlab?, xticks?} */
  function line(box, s) {
    const W = box.clientWidth, H = box.clientHeight, svg = el('svg', { class: 'chart', viewBox: `0 0 ${W} ${H}` }, box);
    const L = 70, R = s.endW || 260, T = 14, B = 54, pw = W - L - R, ph = H - T - B;
    const xs = s.x, x0 = Math.min(...xs), x1 = Math.max(...xs);
    const { min = 0, max = 1, ticks = [], dec = 0, unit = '' } = s.y;
    const X = v => L + ((v - x0) / (x1 - x0)) * pw, Y = v => T + ph - ((v - min) / (max - min)) * ph;
    const g = el('g', { class: 'grid' }, svg), ax = el('g', { class: 'axis' }, svg);
    ticks.forEach(t => { el('line', { x1: L, x2: L + pw, y1: Y(t), y2: Y(t) }, g); txt(ax, L - 14, Y(t) + 6, fmt(t, dec) + unit, '', 'end'); });
    (s.xticks || [x0, x1]).forEach(t => txt(ax, X(t), H - 18, String(t), '', 'middle'));
    if (s.xlab) txt(ax, L + pw, H - 18, s.xlab, '', 'end', { dy: 0 });
    const ends = [];
    s.series.forEach(se => {
      const c = se.us ? C.us : col(se.color);
      const d = se.values.map((v, i) => (v == null ? null : `${i && se.values[i - 1] != null ? 'L' : 'M'}${X(xs[i])},${Y(v)}`)).filter(Boolean).join(' ');
      el('path', { d, fill: 'none', stroke: c, 'stroke-width': se.us ? 4 : 2.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-dasharray': se.dash || 'none' }, svg);
      const li = se.values.length - 1 - [...se.values].reverse().findIndex(v => v != null);
      el('circle', { cx: X(xs[li]), cy: Y(se.values[li]), r: se.us ? 7 : 5, fill: c, stroke: '#1e1e1e', 'stroke-width': 2 }, svg);
      ends.push({ y: Y(se.values[li]), x: X(xs[li]), se, c, v: se.values[li] });
    });
    ends.sort((a, b) => a.y - b.y); // de-collide end labels
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 30) ends[i].y = ends[i - 1].y + 30;
    ends.forEach(e => {
      const t = txt(svg, e.x + 18, e.y + 7, e.se.name, 'lbl' + (e.se.us ? ' us' : ''), 'start', { style: e.se.us ? '' : 'fill: rgb(244 241 236 / .72)' });
      if (s.endVal) { const v = el('tspan', { class: 'val', dx: 10, style: e.se.us ? 'fill:#d8a25e' : '' }, t); v.textContent = fmt(e.v, s.y.dec) + (s.y.unit || ''); }
    });
  }

  /* Before → after dumbbells. spec: {rows:[{label, a, b}], min, max, dec, unit, aName, bName} */
  function dumbbell(box, s) {
    const W = box.clientWidth, H = box.clientHeight, svg = el('svg', { class: 'chart', viewBox: `0 0 ${W} ${H}` }, box);
    const labW = s.labelW || 360, R = 130, n = s.rows.length, rowH = H / n;
    const X = v => labW + ((v - s.min) / (s.max - s.min)) * (W - labW - R);
    s.rows.forEach((r, i) => {
      const y = i * rowH + rowH / 2;
      txt(svg, labW - 28, y + 8, r.label, 'lbl', 'end', { style: 'fill: rgb(244 241 236 / .72)' });
      el('line', { x1: X(s.min), x2: X(s.max), y1: y, y2: y, class: 'base', 'stroke-dasharray': '2 8' }, svg);
      el('line', { x1: X(r.a), x2: X(r.b), y1: y, y2: y, stroke: C.us, 'stroke-width': 4, 'stroke-linecap': 'round', opacity: 0.55 }, svg);
      el('circle', { cx: X(r.a), cy: y, r: 12, fill: C.g1, stroke: SURF, 'stroke-width': 3 }, svg);
      el('circle', { cx: X(r.b), cy: y, r: 14, fill: C.us, stroke: SURF, 'stroke-width': 3 }, svg);
      txt(svg, X(r.a) + (r.b >= r.a ? -18 : 18), y + 8, fmt(r.a, s.dec) + (s.unit || ''), 'lbl', r.b >= r.a ? 'end' : 'start', { style: 'fill: rgb(244 241 236 / .5)' });
      txt(svg, X(r.b) + (r.b >= r.a ? 22 : -22), y + 8, fmt(r.b, s.dec) + (s.unit || ''), 'val us', r.b >= r.a ? 'start' : 'end');
    });
    if (s.aName) { const k = el('g', {}, svg); }
  }

  /* Vertical columns, for an iteration story (v1 → v2 → v3). spec: {cols:[{label,value,us?,note?}], max, dec, unit} */
  function cols(box, s) {
    const W = box.clientWidth, H = box.clientHeight, svg = el('svg', { class: 'chart', viewBox: `0 0 ${W} ${H}` }, box);
    const n = s.cols.length, B = 64, T = 50, gap = s.gap || 28, cw = Math.min(s.colW || 180, (W - gap * (n - 1)) / n);
    const totalW = n * cw + (n - 1) * gap, ox = (W - totalW) / 2, max = s.max || Math.max(...s.cols.map(c => c.value));
    el('line', { x1: 0, x2: W, y1: H - B, y2: H - B, class: 'base' }, svg);
    s.cols.forEach((c, i) => {
      const h = Math.max(4, (c.value / max) * (H - B - T)), x = ox + i * (cw + gap), y = H - B - h;
      bar(svg, x, y, cw, h, 10, c.us ? C.us : col(c.color || 'g2'), 'up');
      txt(svg, x + cw / 2, y - 16, fmt(c.value, s.dec) + (s.unit || ''), 'val' + (c.us ? ' us' : ''), 'middle');
      txt(svg, x + cw / 2, H - B + 36, c.label, 'lbl' + (c.us ? ' us' : ''), 'middle', { style: c.us ? '' : 'fill: rgb(244 241 236 / .72)' });
    });
  }

  /* Waffle / unit grid: n of total, for proportions. spec: {total, on, cols, label?} */
  function waffle(box, s) {
    const W = box.clientWidth, H = box.clientHeight, svg = el('svg', { class: 'chart', viewBox: `0 0 ${W} ${H}` }, box);
    const cols = s.cols || 10, rows = Math.ceil(s.total / cols), gap = s.gap || 8;
    const size = Math.min((W - gap * (cols - 1)) / cols, (H - gap * (rows - 1)) / rows);
    for (let i = 0; i < s.total; i++) {
      const x = (i % cols) * (size + gap), y = Math.floor(i / cols) * (size + gap);
      el('rect', { x, y, width: size, height: size, rx: size * 0.22, fill: i < s.on ? C.us : 'rgb(244 241 234 / 0.1)' }, svg);
    }
  }

  const KINDS = { hbar, line, dumbbell, cols, waffle };
  const render = () => document.querySelectorAll('.chart[data-kind]').forEach(b => {
    if (b.dataset.done) return; b.dataset.done = 1;
    try { KINDS[b.dataset.kind](b, JSON.parse(b.dataset.spec)); } catch (e) { b.textContent = 'chart error: ' + e.message; b.style.color = '#f0a08c'; }
  });
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => { try { toner(); } catch (e) {} render(); });
})();

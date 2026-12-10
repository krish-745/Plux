/* Plux deck motion: present mode plus the house motion doctrine, adapted to a live, presenter-paced deck.

   SEAMS (between slides). The footer nav and the ground stay; the title and body carry the cut.
     default   cut-the-curve LEFT (the current): exit x 0→-230 power4.in 300ms, opacity gone by ~180ms;
               entry x +230→0 power4.out 380ms, igniting at .35 opacity mid-path.
     back      the presenter's key is the force: the same cut, mirrored RIGHT.
     covers    (opn-cover) the wall and its shade are in place at the cut, never slid in: no bright flash behind them.
     seam-up   (class on the incoming slide) elevation, for a conclusion: the same cut on Y, upward.
     seam-pull (class) an inverse zoom on demand: exit 1→.9, entry 1.12→1, with blur.   jump (type A12 ⏎ in Q&A): zoom-through (Z forward).
   BUILDS (inside a slide). Mark elements; no JS needed in lanes.
     data-step="N"  hidden until the Nth advance (→ / space / click). No data-step = plays on arrival.
     data-m="kind"  rise (default) · words · draw · grow · grow-y · count · place · in-l · mark · fade
     data-d="ms"    extra delay (use 300–750 for the pause before a payoff)
     data-cascade="kind" on a parent: its children arrive as a wave, gaps shrinking ×0.84.
   Bespoke CSS keyframes: gate them on .m-shown:not(.m-done) (m-done = shown without motion, e.g. going back).
   Never idle loops. Print, PDF, ?only and scroll view always show the final frame. Keys: Q present from the slide in view ·
   →/space/click next · ← back · Home/End · type A12 or 7 then ⏎ to jump · F fullscreen · Esc or Q leave ·
   appendix chapters: S students · D data · M mastery · P planning · E engineering · A algorithms (CHAPTERS below).
   HOLD. Presenting from the cover starts on its finished frame, fully still (html.hold also stops sky.js and pet.js); the first → plays it.
   APPENDIX. The divider and every A slide are still: no seam, no builds, no drifting ground, no moving Plux (window.__plxStill, sky.js). */
(() => {
  const Q = new URLSearchParams(location.search);
  if (Q.has('only') || matchMedia('print').matches) return;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const EZ = { in4: 'cubic-bezier(.755,.05,.855,.06)', out4: 'cubic-bezier(.23,1,.32,1)', in3: 'cubic-bezier(.55,.055,.675,.19)',
    expo: 'cubic-bezier(.16,1,.3,1)', out2: 'cubic-bezier(.33,1,.68,1)', back: 'cubic-bezier(.34,1.5,.64,1)', lin: 'linear' };
  const root = document.documentElement;
  const slides = [...document.querySelectorAll('section.slide')];
  let cur = -1, step = 0, live = [], cutTimer = null, cutFn = null, buf = '', typedAt = 0;
  const CHAPTERS = { s: 'A1', d: 'A9', m: 'A17', p: 'A21', e: 'A25', a: 'A45' };   // first slide of each appendix chapter: update if slides move

  /* Entries fill BACKWARDS only: hidden during their delay, and gone once finished, so the element returns to its own CSS.
     (A finished translate:0 left behind turns the element into a containing block and re-anchors absolute children.) */
  const anchorsOutside = (el) => el instanceof HTMLElement && getComputedStyle(el).position === 'static' &&
    [...el.querySelectorAll('*')].some((d) => { const p = getComputedStyle(d).position; return (p === 'absolute' || p === 'fixed') && d.offsetParent && !el.contains(d.offsetParent); });
  const MOVE = ['translate', 'scale', 'rotate', 'transform', 'filter'];
  const A = (el, kf, o) => {
    if (RM || !el) return null;
    if (MOVE.some((k) => kf.some((f) => k in f)) && anchorsOutside(el)) {   // moving it would re-anchor its children: keep opacity only
      kf = kf.map((f) => Object.fromEntries(Object.entries(f).filter(([k]) => !MOVE.includes(k))));
      if (!kf.some((f) => Object.keys(f).some((k) => k !== 'offset'))) return null;
    }
    const a = el.animate(kf, { fill: 'backwards', ...o }); live.push(a); return a; };
  const flush = () => { if (cutTimer) { clearTimeout(cutTimer); cutTimer = null; cutFn && cutFn(); }
    live.forEach((a) => { try { if (a.playState !== 'idle') a.finish(); } catch (e) {} }); live = []; };   // never finish() a cancelled exit: it would re-apply its last frame
  const fit = () => root.style.setProperty('--k', Math.min(innerWidth / 1920, innerHeight / 1080));
  const stepOf = (el) => parseInt(el.dataset.step || '0', 10);
  const actors = (s) => [...s.querySelectorAll('[data-m],[data-step],[data-cascade]')];
  const AP = () => true;   // every slide is one click: each build plays on arrival, in its step order
  const maxStep = (s) => AP(s) ? 0 : actors(s).reduce((m, el) => Math.max(m, stepOf(el)), 0);

  /* ---------- one element's arrival ---------- */
  const ON = (d) => [{ opacity: 0, offset: 0 }, { opacity: 1, offset: Math.min(0.04, 16 / Math.max(d, 1)) }, { opacity: 1 }]; // binary pop, not a fade
  function play(el, delay, kind) {
    kind = kind || el.dataset.m || 'rise';
    delay += parseInt(el.dataset.d || '0', 10);
    if (el.dataset.cascade && !el.dataset.m) return cascade(el, delay);
    switch (kind) {
      case 'rise': A(el, ON(420), { duration: 420, delay, easing: 'linear' }); A(el, [{ translate: '0 36px' }, { translate: '0 0' }], { duration: 420, delay, easing: EZ.out4 }); break;
      case 'in-l': A(el, [{ opacity: 0.35 }, { opacity: 1 }], { duration: 380, delay, easing: EZ.out4 }); A(el, [{ translate: '230px 0' }, { translate: '0 0' }], { duration: 380, delay, easing: EZ.out4 }); break;
      case 'place': A(el, ON(560), { duration: 560, delay }); A(el, [{ translate: '0 -22px', scale: '1.03' }, { translate: '0 0', scale: '1' }], { duration: 560, delay, easing: EZ.expo }); break;
      case 'mark': A(el, ON(460), { duration: 460, delay }); A(el, [{ scale: '.6' }, { scale: '1' }], { duration: 460, delay, easing: EZ.back }); break;
      case 'fade': A(el, [{ opacity: 0 }, { opacity: 1 }], { duration: 280, delay, easing: EZ.out2 }); break;
      case 'grow': case 'grow-y': {
        el.style.transformOrigin = kind === 'grow' ? '0 50%' : '50% 100%'; el.style.transformBox = 'fill-box';
        A(el, ON(640), { duration: 640, delay }); A(el, [{ scale: kind === 'grow' ? '0 1' : '1 0' }, { scale: '1 1' }], { duration: 640, delay, easing: EZ.out4 }); break; }
      case 'words': words(el, delay); break;
      case 'draw': draw(el, delay); break;
      case 'count': count(el, delay); break;
      default: A(el, ON(300), { duration: 300, delay });
    }
  }
  function cascade(parent, delay) {   // §6 waterfall entry: overlap, don't queue; gaps shrink
    let t = delay, g = 70;
    [...parent.children].forEach((c) => { play(c, t, c.dataset.m || parent.dataset.cascade); t += g; g *= 0.84; });
  }
  function words(el, delay) {
    if (!el.dataset.split) {
      const walk = (n) => [...n.childNodes].forEach((c) => {
        if (c.nodeType === 3) { const f = document.createDocumentFragment(); c.textContent.split(/(\s+)/).forEach((w) => {
          if (!w) return; if (/^\s+$/.test(w)) { f.append(w); return; }
          const s = document.createElement('span'); s.className = 'mw'; s.textContent = w; f.append(s); }); c.replaceWith(f); }
        else if (c.nodeType === 1) walk(c);
      });
      walk(el); el.dataset.split = '1';
    }
    let t = delay, g = 55;
    const ws = [...el.querySelectorAll('.mw')];
    ws.forEach((w, i) => { const last = i === ws.length - 1, d = last ? 200 : 150;
      A(w, ON(d), { duration: d, delay: t }); A(w, [{ translate: `0 ${last ? 64 : 44}px` }, { translate: '0 0' }], { duration: d, delay: t, easing: EZ.out4 });
      t += g; g = Math.max(g * 0.84, 18); });
  }
  function draw(el, delay) {   // chalk is drawn, not faded: strokes write themselves, labels land as the line arrives
    const shapes = el.matches('path,line,polyline,polygon,circle,ellipse,rect') ? [el] : [...el.querySelectorAll('path,line,polyline,polygon,circle,ellipse,rect')];
    const n = shapes.length, per = n > 1 ? Math.min(60, 500 / n) : 0;
    shapes.forEach((p, i) => {
      const cs = getComputedStyle(p); let L = 0;
      try { L = p.getTotalLength(); } catch (e) {}
      const d = 520 + Math.min(L, 1200) * 0.35;
      if (!L || cs.stroke === 'none' || (cs.strokeDasharray && cs.strokeDasharray !== 'none')) { A(p, [{ opacity: 0 }, { opacity: 1 }], { duration: 320, delay: delay + i * per, easing: EZ.out2 }); return; }
      A(p, ON(d), { duration: d, delay: delay + i * per });   // out of sight until its turn: fills and round caps would show as stray dots
      A(p, [{ strokeDasharray: `${L} ${L + 2}`, strokeDashoffset: L + 1 }, { strokeDasharray: `${L} ${L + 2}`, strokeDashoffset: 0 }], { duration: d, delay: delay + i * per, easing: EZ.out2 });   // the 1px slack keeps the next dash off the far end
    });
    el.querySelectorAll('text, .lbl').forEach((t, i) => A(t, ON(260), { duration: 260, delay: delay + 380 + i * Math.min(40, 400 / (i + 1)) }));
  }
  /* The product's RollingNumber (frontend/src/base/motion/RollingNumber.tsx): every digit is a reel of 0–9, three times
     over, that turns the right way round to its place, each a beat behind the one to its right. Signs and units stay put.
     Same reel, easing and mask; ROLL slows it for a projector. The reels lie over the real text and leave when they land. */
  const ROLL = 2.4, SPRING = 'linear(0, 0.012, 0.047 2.6%, 0.184 5.3%, 0.394 8.6%, 0.689 13.4%, 0.876 17.7%, 0.99 22.1%, 1.046 26.4%, 1.064 30.6%, 1.06 35.4%, 1.026 45.6%, 1.003 58.2%, 0.998 71%, 1)';
  const STRIP = Array.from({ length: 30 }, (_, i) => `<rn-d>${i % 10}</rn-d>`).join('');   // own tag names: the tiles style every span, b and i inside them
  function count(el, delay) {
    el.rnOff?.();
    const text = el.textContent, num = text.match(/[\d,]*\.?\d+/); if (!num || RM) return;
    const dec = (num[0].split('.')[1] || '').length, to = parseFloat(num[0].replace(/,/g, '')), from = parseFloat(el.dataset.from || '0');
    const isD = (c) => c >= '0' && c <= '9', n = [...num[0]].filter(isD).length;
    const was = from.toFixed(dec).replace('.', '').padStart(n, '0').slice(-n), up = to >= from;
    const svg = el instanceof SVGElement, cs = getComputedStyle(el), ls = parseFloat(cs.letterSpacing) || 0, o = el.getBoundingClientRect(), k = svg ? 1 : o.width / el.offsetWidth || 1;
    const at = (i) => { if (svg) return el.getExtentOfChar(i);
      const r = document.createRange(); r.setStart(el.firstChild, i); r.setEnd(el.firstChild, i + 1); const b = r.getBoundingClientRect();
      return { x: (b.x - o.x) / k, y: (b.y - o.y) / k, width: b.width / k, height: b.height / k }; };
    const box = document.createElement('rn-box'); box.className = 'rn'; box.setAttribute('aria-hidden', 'true');
    for (const p of ['fontFamily', 'fontSize', 'fontWeight', 'fontFeatureSettings', 'fontVariationSettings', 'fontVariantNumeric']) box.style[p] = cs[p];
    box.style.color = svg ? cs.fill : cs.color;
    const dur = 520 * ROLL, beat = 28 * ROLL, turns = []; let d = 0;
    [...text].forEach((c, i) => {
      const b = at(i), s = document.createElement('rn-c'), reel = isD(c) && i >= num.index && i < num.index + num[0].length;
      s.style.cssText = `left:${b.x}px;top:${b.y}px;width:${b.width - ls}px;height:${b.height}px;line-height:${b.height}px`;
      if (!reel) s.textContent = c;
      else {
        const a = +was[d], z = +c, end = 10 + a + (up ? (z - a + 10) % 10 : -((a - z + 10) % 10)); d++;
        s.className = 'rn-reel'; s.innerHTML = `<rn-strip>${STRIP}</rn-strip>`; turns.push([s.firstChild, -(10 + a) * b.height, -end * b.height, (n - d) * beat]);
      }
      box.append(s);
    });
    let host = box;
    if (svg) { const t = el.closest('text'); host = document.createElementNS('http://www.w3.org/2000/svg', 'foreignObject');
      host.setAttribute('width', 1); host.setAttribute('height', 1); host.style.overflow = 'visible';
      if (t.hasAttribute('transform')) host.setAttribute('transform', t.getAttribute('transform'));
      host.append(box); t.after(host); }
    else { el.style.position = 'relative'; el.append(box); }
    el.rnOff = () => { host.remove(); if (!svg) el.style.position = ''; el.rnOff = null; };
    const off = el.rnOff, total = delay + dur + n * beat, hide = A(el, [{ visibility: 'hidden' }, { visibility: 'hidden' }], { duration: total });
    hide.onfinish = hide.oncancel = () => { if (el.rnOff === off) off(); };
    A(box, ON(300), { duration: 300, delay });
    turns.forEach(([strip, y0, y1, lag]) => { strip.style.transform = `translateY(${y1}px)`;
      A(strip, [{ transform: `translateY(${y0}px)` }, { transform: `translateY(${y1}px)` }], { duration: dur, delay: delay + lag, easing: SPRING }); });
  }

  /* ---------- builds ---------- */
  function reveal(s, n, base) {
    let t = base, g = 60, spent = 0; const ap = AP(s);
    actors(s).forEach((el) => {
      if ((ap ? n !== 0 : stepOf(el) !== n) || el.parentElement.closest('[data-cascade]')) return;   // cascade children play with their parent
      el.classList.remove('m-done'); el.classList.add('m-shown');
      play(el, t + (ap ? stepOf(el) * 420 : 0));
      if (!el.dataset.d && spent < 500) { t += g; spent += g; g *= 0.84; }   // total stagger ≤ 500ms
    });
  }
  function settle(s, upto) {   // final frame, no motion (going back, or reduced motion)
    if (AP(s) && upto >= 0) upto = 1e9;
    actors(s).forEach((el) => { if (stepOf(el) <= upto) el.classList.add('m-shown', 'm-done'); else el.classList.remove('m-shown', 'm-done');   // m-done: shown without motion, so CSS keyframes gated on .m-shown:not(.m-done) don't replay
      if (el.dataset.fin) el.textContent = el.dataset.fin; });
  }

  /* ---------- seams ---------- */
  const parts = (s) => [...s.querySelectorAll(':scope > .head, :scope > .body')].flatMap(movers);
  function movers(p) {   // the layers a seam may move without re-anchoring anything: a part, or its children if it anchors outside
    if (!anchorsOutside(p)) return [p];
    return [...p.children].flatMap((c) => { const cs = getComputedStyle(c).position; return (cs === 'absolute' || cs === 'fixed') ? [c] : movers(c); });
  }
  const seamOn = (els) => { window.__plxSeam = true; els.forEach((e) => { e.style.willChange = 'translate, scale, opacity, filter'; }); };
  const seamOff = (els) => { els.forEach((e) => { e.style.willChange = ''; }); window.__plxSeam = false; };
  function seamKind(from, to, dir, jump) {
    if (jump) return 'push';
    if (dir < 0) return 'right';
    const t = slides[to];
    if (t.classList.contains('seam-up')) return 'up';
    if (t.classList.contains('seam-pull')) return 'pull';
    return 'left';
  }
  /* The footer nav stays put across a seam; when the section changes, its pill glides from the old item to the new one
     (expo out, like the entry), and the new label slides in behind it. Same section: nothing moves. */
  const navOn = (s) => { const li = s ? [...s.querySelectorAll('.foot .topnav li')] : []; return [li, li.findIndex((l) => l.querySelector('.tn.on'))]; };
  function navMorph(a, b) {
    if (RM || a < 0) return;
    const [items, ti] = navOn(slides[b]), [, si] = navOn(slides[a]);
    if (ti < 0 || si === ti) return;
    const ul = items[ti].parentElement, on = items[ti].querySelector('.tn');
    ul.querySelectorAll('.tn-ghost').forEach((g) => g.remove());
    const g = document.createElement('i'); g.className = 'tn-ghost'; ul.prepend(g);
    const to = { left: items[ti].offsetLeft + 'px', width: on.offsetWidth + 'px' };
    const from = si >= 0 && items[si] ? { left: items[si].offsetLeft + 'px', width: items[si].querySelector('.tn').offsetWidth + 'px' } : { ...to, opacity: 0, scale: '.85' };
    on.classList.add('tn-morph');
    const m = g.animate([{ opacity: 1, scale: '1', ...from }, { opacity: 1, scale: '1', ...to }], { duration: 460, easing: EZ.expo, fill: 'forwards' });
    const lab = on.querySelector('b');
    if (lab) lab.animate([{ opacity: 0, translate: (si > ti ? '10px' : '-10px') + ' 0' }, { opacity: 1, translate: '0 0' }], { duration: 300, delay: 140, easing: EZ.out2, fill: 'backwards' });
    const done = () => { on.classList.remove('tn-morph'); g.remove(); };
    m.finished.then(done, done);
  }
  function show(i) { slides.forEach((s, k) => s.classList.toggle('is-cur', k === i)); try { window.__plxSky && window.__plxSky(slides[i]); } catch (e) {} }
  function go(n, opt = {}) {
    n = Math.max(0, Math.min(slides.length - 1, n)); if (n === cur) return;
    root.classList.remove('hold'); flush();
    const from = cur, dir = n > cur ? 1 : -1, still = window.__plxStill, kind = from < 0 || still(slides[n]) ? 'none' : seamKind(from, n, dir, opt.jump);
    const inS = slides[n], outP = from >= 0 && !still(slides[from]) ? parts(slides[from]) : [];   // inP is measured after show(): hidden slides have no offsetParent
    const complete = dir < 0 || opt.complete || still(inS);
    settle(inS, complete ? maxStep(inS) : -1);
    cur = n; step = complete ? maxStep(inS) : 0;
    history.replaceState(null, '', '#' + inS.dataset.n);
    const enter = () => {
      show(n); cutTimer = null; cutFn = null;
      if (kind !== 'none') navMorph(from, n);
      const inP = parts(inS);
      const X = inS.classList.contains('opn-cover') ? null : { left: ['230px 0', '0 0'], right: ['-230px 0', '0 0'], up: ['0 230px', '0 0'] }[kind];
      if (kind !== 'none' && !RM) seamOn(inP);
      let last = null;
      inP.forEach((p) => {   // entry ≈ 127% of exit (cut-the-curve), igniting mid-path at .35 opacity
        if (X) { last = A(p, [{ translate: X[0] }, { translate: X[1] }], { duration: 400, easing: EZ.out4 }); A(p, [{ opacity: 0.35 }, { opacity: 1 }], { duration: 260, easing: EZ.out2 }); }
        else if (kind === 'pull' || kind === 'push') { const s0 = kind === 'pull' ? '1.12' : '.9';
          last = A(p, [{ scale: s0, filter: 'blur(6px)', opacity: 0.15 }, { scale: '1', filter: 'blur(0px)', opacity: 1 }], { duration: 520, easing: EZ.expo }); }
      });
      if (last) last.finished.then(() => seamOff(inP), () => seamOff(inP)); else seamOff(inP);
      if (!complete) reveal(inS, 0, kind === 'pull' || kind === 'push' ? 520 : kind === 'none' ? 0 : 220);
    };
    if (kind === 'none' || RM || !outP.length) { enter(); return; }
    // exits hold their last frame until the cut (fill forwards), and the fade ends just before the cut: no dead air
    let cut = 250; seamOn(outP);
    const OUT = { fill: 'forwards' };
    outP.forEach((p) => {
      if (kind === 'pull' || kind === 'push') { cut = 200;
        A(p, [{ scale: '1', filter: 'blur(0px)' }, { scale: kind === 'pull' ? '.9' : '1.1', filter: 'blur(6px)' }], { duration: 200, easing: EZ.in3, ...OUT });
        A(p, [{ opacity: 1 }, { opacity: 0 }], { duration: 190, easing: 'linear', ...OUT });
      } else {
        const to = { left: '-230px 0', right: '230px 0', up: '0 -230px' }[kind];
        A(p, [{ translate: '0 0' }, { translate: to }], { duration: 250, easing: EZ.in4, ...OUT });
        A(p, [{ opacity: 1 }, { opacity: 0 }], { duration: 235, easing: EZ.in3, ...OUT });
      }
    });
    cutFn = () => { outP.forEach((p) => p.getAnimations().forEach((a) => a.cancel())); seamOff(outP); enter(); };
    cutTimer = setTimeout(cutFn, cut);
  }
  function next() {
    if (cut_pending()) { flush(); return; }
    const s = slides[cur];
    if (root.classList.contains('hold')) { root.classList.remove('hold'); settle(s, -1); void s.offsetWidth; reveal(s, 0, 0); return; }   // the reflow lets CSS keyframes start over
    if (step < maxStep(s)) { step++; reveal(s, step, 0); } else go(cur + 1);
  }
  const cut_pending = () => !!cutTimer;
  function prev() { go(cur - 1); }

  /* ---------- present mode ---------- */
  function inView() {   // the slide showing most on the page; the upper one if two show equally
    let best = 0, most = 0;
    slides.forEach((s, i) => { const r = s.getBoundingClientRect(), v = Math.min(r.bottom, innerHeight) - Math.max(r.top, 0); if (v > most + 1) { most = v; best = i; } });
    return best;
  }
  function enterPresent(here) {   // Q starts from the slide in view; ?present#N starts from N
    if (root.classList.contains('present')) return;
    const seen = here === true ? inView() : -1;   // measured before present mode hides the page
    root.classList.add('present'); fit();
    const h = decodeURIComponent(location.hash.slice(1)), at = seen >= 0 ? seen : slides.findIndex((s) => s.dataset.n === h);
    const start = Math.max(at, 0), hold = start === 0 && !RM;
    cur = -1; go(start, { complete: hold }); root.classList.toggle('hold', hold);
  }
  function leavePresent() {
    flush(); root.classList.remove('present', 'hold');
    slides.forEach((s) => { s.classList.remove('is-cur'); settle(s, 1e9); });
    if (cur >= 0) slides[cur].scrollIntoView();
  }
  addEventListener('resize', fit);
  addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || /input|textarea/i.test(e.target.tagName)) return;
    const k = e.key, P = root.classList.contains('present'), chap = slides.findIndex((s) => s.dataset.n === CHAPTERS[k.toLowerCase()]);
    if (chap >= 0) {   // A opens its chapter at once and may also start a number (A36 ⏎)
      buf = k.toLowerCase() === 'a' ? 'A' : ''; typedAt = e.timeStamp;
      if (P) go(chap, { jump: true }); else slides[chap].scrollIntoView();
      return;
    }
    if (!P) { if (k === 'q' || k === 'Q') { e.preventDefault(); enterPresent(true); } return; }
    if (/^[0-9]$/.test(k)) { if (e.timeStamp - typedAt > 2000) buf = ''; buf += k; typedAt = e.timeStamp; return; }   // a pause starts a new number
    if (k === 'Enter' && /\d/.test(buf)) { const i = slides.findIndex((s) => s.dataset.n === buf); buf = ''; if (i >= 0) go(i, { jump: true, complete: false }); e.preventDefault(); return; }
    buf = '';
    if (['ArrowRight', 'PageDown', ' ', 'Enter'].includes(k)) { e.preventDefault(); next(); }
    else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(k)) { e.preventDefault(); prev(); }
    else if (k === 'Home') go(0, { complete: true }); else if (k === 'End') go(slides.length - 1, { complete: true });
    else if (k === 'f' || k === 'F') { document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen(); }
    else if (k === 'Escape' || k === 'q' || k === 'Q') leavePresent();
  });
  addEventListener('click', (e) => {
    if (!root.classList.contains('present') || e.target.closest('a,button,video')) return;
    const li = e.target.closest('.foot .topnav li');   // a nav item jumps to the first slide of its section
    if (li) { const idx = [...li.parentElement.querySelectorAll(':scope > li')].indexOf(li), t = slides.findIndex((s) => navOn(s)[1] === idx);
      if (t >= 0 && t !== cur) { flush(); go(t, { jump: true, complete: false }); } return; }
    next();
  });
  if (Q.has('present')) (document.fonts ? document.fonts.ready : Promise.resolve()).then(enterPresent);
  window.PluxMotion = { go: (n) => go(slides.findIndex((s) => s.dataset.n === String(n))), next, prev, enterPresent };
})();

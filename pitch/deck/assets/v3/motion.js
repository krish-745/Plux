/* Plux deck motion: present mode plus the house motion doctrine, adapted to a live, presenter-paced deck.

   SEAMS (between slides). The footer nav and the ground stay; the title and body carry the cut.
     default   cut-the-curve LEFT (the current): exit x 0→-230 power4.in 300ms, opacity gone by ~180ms;
               entry x +230→0 power4.out 380ms, igniting at .35 opacity mid-path.
     back      the presenter's key is the force: the same cut, mirrored RIGHT.
     era       Then→Now, Now→Next: inverse zoom (Z back, ARRIVAL): exit 1→.8 + 10px blur, entry 1.25→1.
     seam-up   (class on the incoming slide) elevation, for a conclusion: the same cut on Y, upward.
     seam-pull (class) the inverse zoom on demand.   jump (type A12 ⏎ in Q&A): zoom-through (Z forward).
   BUILDS (inside a slide). Mark elements; no JS needed in lanes.
     data-step="N"  hidden until the Nth advance (→ / space / click). No data-step = plays on arrival.
     data-m="kind"  rise (default) · words · draw · grow · grow-y · count · place · in-l · mark · fade
     data-d="ms"    extra delay (use 300–750 for the pause before a payoff)
     data-cascade="kind" on a parent: its children arrive as a wave, gaps shrinking ×0.84.
   Bespoke CSS keyframes: gate them on .m-shown:not(.m-done) (m-done = shown without motion, e.g. going back).
   Never idle loops. Print, PDF, ?only and scroll view always show the final frame. Keys: P present ·
   →/space/click next · ← back · Home/End · type A12 or 7 then ⏎ to jump · F fullscreen · Esc leave. */
(() => {
  const Q = new URLSearchParams(location.search);
  if (Q.has('only') || matchMedia('print').matches) return;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const EZ = { in4: 'cubic-bezier(.755,.05,.855,.06)', out4: 'cubic-bezier(.23,1,.32,1)', in3: 'cubic-bezier(.55,.055,.675,.19)',
    expo: 'cubic-bezier(.16,1,.3,1)', out2: 'cubic-bezier(.33,1,.68,1)', back: 'cubic-bezier(.34,1.5,.64,1)', lin: 'linear' };
  const root = document.documentElement;
  const slides = [...document.querySelectorAll('section.slide')];
  let cur = -1, step = 0, live = [], cutTimer = null, cutFn = null, buf = '';

  const A = (el, kf, o) => { if (RM || !el) return null; const a = el.animate(kf, { fill: 'both', ...o }); live.push(a); return a; };
  const flush = () => { if (cutTimer) { clearTimeout(cutTimer); cutTimer = null; cutFn && cutFn(); } live.forEach((a) => { try { a.finish(); } catch (e) {} }); live = []; };
  const fit = () => root.style.setProperty('--k', Math.min(innerWidth / 1920, innerHeight / 1080));
  const stepOf = (el) => parseInt(el.dataset.step || '0', 10);
  const actors = (s) => [...s.querySelectorAll('[data-m],[data-step],[data-cascade]')];
  const maxStep = (s) => actors(s).reduce((m, el) => Math.max(m, stepOf(el)), 0);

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
      A(p, [{ strokeDasharray: `${L} ${L}`, strokeDashoffset: L }, { strokeDasharray: `${L} ${L}`, strokeDashoffset: 0 }], { duration: d, delay: delay + i * per, easing: EZ.out2 });
    });
    el.querySelectorAll('text, .lbl').forEach((t, i) => A(t, ON(260), { duration: 260, delay: delay + 380 + i * Math.min(40, 400 / (i + 1)) }));
  }
  function count(el, delay) {   // sequenced UI life: the number ticks to its value, formatting kept
    const fin = el.dataset.fin || (el.dataset.fin = el.textContent);
    const m = fin.match(/^([^\d-]*?)(-?[\d,]*\.?\d+)(.*)$/s); if (!m || RM) return;
    const [, pre, num, post] = m, dec = (num.split('.')[1] || '').length, comma = num.includes(','), to = parseFloat(num.replace(/,/g, ''));
    const from = parseFloat(el.dataset.from || '0'), dur = 900, t0 = performance.now() + delay;
    const fmt = (v) => { let s = v.toFixed(dec); if (comma) { const [a, b] = s.split('.'); s = a.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (b ? '.' + b : ''); } return pre + s + post; };
    el.textContent = fmt(from);
    const tick = (now) => { if (el.dataset.fin !== fin) return; const p = Math.min(Math.max((now - t0) / dur, 0), 1), e = 1 - Math.pow(2, -10 * p);
      el.textContent = p >= 1 ? fin : fmt(from + (to - from) * e); if (p < 1) requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
    live.push({ finish: () => { el.textContent = fin; } });
  }

  /* ---------- builds ---------- */
  function reveal(s, n, base) {
    let t = base, g = 60, spent = 0;
    actors(s).forEach((el) => {
      if (stepOf(el) !== n || el.parentElement.closest('[data-cascade]')) return;   // cascade children play with their parent
      el.classList.remove('m-done'); el.classList.add('m-shown');
      play(el, t);
      if (!el.dataset.d && spent < 500) { t += g; spent += g; g *= 0.84; }   // total stagger ≤ 500ms
    });
  }
  function settle(s, upto) {   // final frame, no motion (going back, or reduced motion)
    actors(s).forEach((el) => { if (stepOf(el) <= upto) el.classList.add('m-shown', 'm-done'); else el.classList.remove('m-shown', 'm-done');   // m-done: shown without motion, so CSS keyframes gated on .m-shown:not(.m-done) don't replay
      if (el.dataset.fin) el.textContent = el.dataset.fin; });
  }

  /* ---------- seams ---------- */
  const parts = (s) => [...s.querySelectorAll(':scope > .head, :scope > .body')];
  function seamKind(from, to, dir, jump) {
    if (jump) return 'push';
    if (dir < 0) return 'right';
    const t = slides[to];
    if (t.classList.contains('seam-up')) return 'up';
    if (t.classList.contains('seam-pull')) return 'pull';
    if (from >= 0 && slides[from].dataset.era && t.dataset.era && slides[from].dataset.era !== t.dataset.era) return 'pull';
    return 'left';
  }
  function show(i) { slides.forEach((s, k) => s.classList.toggle('is-cur', k === i)); }
  function go(n, opt = {}) {
    n = Math.max(0, Math.min(slides.length - 1, n)); if (n === cur) return;
    flush();
    const from = cur, dir = n > cur ? 1 : -1, kind = from < 0 ? 'none' : seamKind(from, n, dir, opt.jump);
    const inS = slides[n], outP = from >= 0 ? parts(slides[from]) : [], inP = parts(inS);
    const complete = dir < 0 || opt.complete;
    settle(inS, complete ? maxStep(inS) : -1);
    cur = n; step = complete ? maxStep(inS) : 0;
    history.replaceState(null, '', '#' + inS.dataset.n);
    const enter = () => {
      show(n); cutTimer = null; cutFn = null;
      const X = { left: ['230px 0', '0 0'], right: ['-230px 0', '0 0'], up: ['0 230px', '0 0'] }[kind];
      inP.forEach((p) => {
        if (X) { A(p, [{ translate: X[0] }, { translate: X[1] }], { duration: 380, easing: EZ.out4 }); A(p, [{ opacity: 0.35 }, { opacity: 1 }], { duration: 380, easing: EZ.out4 }); }
        else if (kind === 'pull' || kind === 'push') { const s0 = kind === 'pull' ? '1.25' : '.75';
          A(p, [{ scale: s0, filter: 'blur(10px)', opacity: 0.15 }, { scale: '1', filter: 'blur(0px)', opacity: 1 }], { duration: 520, easing: EZ.expo }); }
      });
      if (!complete) reveal(inS, 0, kind === 'pull' || kind === 'push' ? 520 : kind === 'none' ? 0 : 220);
    };
    if (kind === 'none' || RM || !outP.length) { enter(); return; }
    let cut = 300;
    outP.forEach((p) => {
      if (kind === 'pull' || kind === 'push') { cut = 220;
        A(p, [{ scale: '1', filter: 'blur(0px)' }, { scale: kind === 'pull' ? '.8' : '1.2', filter: 'blur(10px)' }], { duration: 220, easing: EZ.in3 });
        A(p, [{ opacity: 1 }, { opacity: 0.15 }], { duration: 220, easing: 'linear' });
      } else {
        const to = { left: '-230px 0', right: '230px 0', up: '0 -230px' }[kind];
        A(p, [{ translate: '0 0' }, { translate: to }], { duration: 300, easing: EZ.in4 });
        A(p, [{ opacity: 1 }, { opacity: 0 }], { duration: 180, easing: 'linear' });
      }
    });
    const out = slides[from];
    cutFn = () => { out.querySelectorAll(':scope > .head, :scope > .body').forEach((p) => p.getAnimations().forEach((a) => a.cancel())); enter(); };
    cutTimer = setTimeout(cutFn, cut);
  }
  function next() {
    if (cut_pending()) { flush(); return; }
    const s = slides[cur];
    if (step < maxStep(s)) { step++; reveal(s, step, 0); } else go(cur + 1);
  }
  const cut_pending = () => !!cutTimer;
  function prev() { go(cur - 1); }

  /* ---------- present mode ---------- */
  function enterPresent() {
    if (root.classList.contains('present')) return;
    root.classList.add('present'); fit();
    const h = decodeURIComponent(location.hash.slice(1)), at = slides.findIndex((s) => s.dataset.n === h);
    cur = -1; go(at >= 0 ? at : 0);
  }
  function leavePresent() {
    flush(); root.classList.remove('present');
    slides.forEach((s) => { s.classList.remove('is-cur'); settle(s, 1e9); });
    if (cur >= 0) slides[cur].scrollIntoView();
  }
  addEventListener('resize', fit);
  addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || /input|textarea/i.test(e.target.tagName)) return;
    const k = e.key, P = root.classList.contains('present');
    if (!P) { if (k === 'p' || k === 'P') { e.preventDefault(); enterPresent(); } return; }
    if (/^[0-9aA]$/.test(k)) { buf += k.toUpperCase(); return; }
    if (k === 'Enter' && buf) { const i = slides.findIndex((s) => s.dataset.n === buf); buf = ''; if (i >= 0) go(i, { jump: true, complete: false }); e.preventDefault(); return; }
    buf = '';
    if (['ArrowRight', 'PageDown', ' ', 'Enter'].includes(k)) { e.preventDefault(); next(); }
    else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(k)) { e.preventDefault(); prev(); }
    else if (k === 'Home') go(0, { complete: true }); else if (k === 'End') go(slides.length - 1, { complete: true });
    else if (k === 'f' || k === 'F') { document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen(); }
    else if (k === 'Escape' || k === 'p' || k === 'P') leavePresent();
  });
  addEventListener('click', (e) => { if (root.classList.contains('present') && !e.target.closest('a,button,video')) next(); });
  if (Q.has('present')) (document.fonts ? document.fonts.ready : Promise.resolve()).then(enterPresent);
  window.PluxMotion = { go: (n) => go(slides.findIndex((s) => s.dataset.n === String(n))), next, prev, enterPresent };
})();

/* Plux, alive: the product's own avatar engine (plux-engine.js, bundled unchanged from the prototype's avatar lab:
   src/bot + src/plux) drives every mascot in the deck. Blinks, gaze drift, expression blends and state morphs are the
   engine's; this file only says what Plux feels on each slide and where it looks.
   - each main slide sets a mood (data-mood, build/pet.py): an expression, and sometimes a state to morph through
   - a slide's arrival is a cause: Plux opens wide, then settles into the slide's mood
   - every element that builds in draws a glance (the same path as following the cursor in the app)
   - the presenter's pointer is followed while it moves
   Only mascots on the slide being shown run. Print, PDF and ?only stills draw one resting frame in the mood. */
(function () {
  const P = window.PluxEngine; if (!P) return;
  const STILL = matchMedia('print').matches || matchMedia('(prefers-reduced-motion: reduce)').matches || /[?&]only=/.test(location.search);
  // where the head sits in its square canvas (measured: x 4.6–94.2 %, y 12.9–79.3 %)
  const BOX = { x0: 0.046, y0: 0.129, w: 0.896, h: 0.664 };
  // mood → expression, plus an optional state to pass through on arrival (and how long to hold it)
  const MOODS = {
    excite: { e: 'excite', via: 'wink', hold: 0.9 }, curieux: { e: 'curieux' }, triste: { e: 'triste' },
    confus: { e: 'confus', via: 'thinking', hold: 1.3 }, mefiant: { e: 'mefiant' }, attentif: { e: 'attentif' },
    heureux: { e: 'heureux' }, fier: { e: 'fier' }, timide: { e: 'timide', via: 'thinking', hold: 1.2 },
    hilare: { e: 'heureux', via: 'wink', hold: 0.9 }, neutre: { e: 'neutre' },
  };
  const shape = P.SHAPE_BY_ID.get('plux-head').radii, expr = (id) => P.EXPRESSION_BY_ID.get(id) || null;
  const moodOf = (sl) => MOODS[(sl && sl.dataset.mood) || 'neutre'] || MOODS.neutre;

  function make(img) {
    const sl = img.closest('section.slide'), cs = getComputedStyle(img);
    const h = img.getBoundingClientRect().height || parseFloat(cs.height) || 34;
    const S = h / BOX.h, w = S * BOX.w;
    const box = document.createElement('span'); box.className = 'pet ' + img.className;
    box.style.cssText = `position:relative;display:block;flex:none;width:${w.toFixed(1)}px;height:${h.toFixed(1)}px`;
    const c = document.createElement('canvas'); const px = Math.round(S * 2.5);
    c.width = c.height = px; c.setAttribute('role', 'img'); c.setAttribute('aria-label', 'Plux');
    c.style.cssText = `position:absolute;left:${(-BOX.x0 * S).toFixed(1)}px;top:${(-BOX.y0 * S).toFixed(1)}px;width:${S.toFixed(1)}px;height:${S.toFixed(1)}px;pointer-events:none`;
    box.append(c); img.replaceWith(box);
    const ground = (sl && getComputedStyle(sl).getPropertyValue('--ground').trim()) || '#121916';
    const m = moodOf(sl);
    return { c, sl, px, tone: { body: '#f6f0e4', face: ground }, engine: new P.BotEngine(P.RAYON, 'idle', shape, expr(m.e)), clock: 0, glance: null, aiming: false, turnSince: 0, back: Infinity };
  }
  const draw = (p, t) => P.paint(p.c.getContext('2d'), p.engine.sample(t), p.px, p.tone);

  const pets = [...document.querySelectorAll('img[src$="mascot-tight.svg"], img[src$="brand/mascot.svg"]')].filter((i) => !i.closest('.no-pet')).map(make);
  pets.forEach((p) => draw(p, P.POSES.idle));
  /* printing: every Plux back to its resting pose in the slide's mood, never caught mid-blink or mid-morph */
  const rest = () => pets.forEach((p) => { p.engine = new P.BotEngine(P.RAYON, 'idle', shape, expr(moodOf(p.sl).e)); p.back = Infinity; p.pending = false; draw(p, P.POSES.idle); });
  addEventListener('beforeprint', rest); matchMedia('print').addEventListener?.('change', (e) => e.matches && rest());
  if (STILL || !pets.length) return;

  const bySlide = new Map();
  pets.forEach((p) => { if (!p.sl || window.__plxStill(p.sl)) return; if (!bySlide.has(p.sl)) bySlide.set(p.sl, []); bySlide.get(p.sl).push(p); });
  const on = new Set();
  const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting ? on.add(e.target) : on.delete(e.target)), { threshold: 0.3 });
  bySlide.forEach((_, sl) => io.observe(sl));
  const live = () => { if (!document.documentElement.classList.contains('present')) return [...on]; const c = document.querySelector('section.slide.is-cur'); return c ? [c] : []; };

  /* arrival: wide eyes (or the mood's own state), then the mood */
  function arrive(sl) { (bySlide.get(sl) || []).forEach((p) => { p.pending = true; }); }
  /* seen: no ancestor is still faded out by its own entrance, so the reaction is never spent unseen */
  const seen = (p) => { for (let e = p.c; e && e !== p.sl; e = e.parentElement) if (parseFloat(getComputedStyle(e).opacity) < 0.6) return false; return true; };
  function react(p) {
    const m = moodOf(p.sl);
    { p.pending = false;
      p.engine.setExpression(expr('surpris'), p.clock);
      p.engine.setState(m.via || 'wide', p.clock);
      p.back = p.clock + (m.hold || 0.55); p.mood = m;
    }
  }
  /* each build that lands draws a glance toward it */
  const mo = new MutationObserver((ms) => {
    for (const r of ms) {
      const t = r.target; if (!t.classList || !t.classList.contains('m-shown') || t.classList.contains('m-done')) continue;
      const ps = bySlide.get(t.closest('section.slide')); if (!ps) continue;
      const b = t.getBoundingClientRect(); if (!b.width) continue;
      ps.forEach((p) => { if (!p.glance || p.clock > p.glance.lock) p.glance = { x: b.left + b.width / 2, y: b.top + b.height / 2, until: p.clock + 0.9, lock: p.clock + 0.3 }; });
    }
  });
  bySlide.forEach((_, sl) => mo.observe(sl, { subtree: true, attributes: true, attributeFilter: ['class'] }));
  let pointer = null, movedAt = -1e9;
  addEventListener('pointermove', (e) => { if (e.pointerType !== 'touch') { pointer = { x: e.clientX, y: e.clientY }; movedAt = performance.now(); } });

  /* the app's follow (PluxAvatar.tsx), facing the viewer */
  function aim(p, now) {
    if (p.glance && p.clock > p.glance.until) p.glance = null;
    const at = p.glance || (now - movedAt < 2500 ? pointer : null);
    if (!at || !P.STATE_BY_ID.get(p.engine.state)?.baseFace) { if (p.aiming) { p.engine.setLook(null, p.clock, P.TURN_TIME); p.aiming = false; } return; }
    const box = p.c.getBoundingClientRect(); if (!box.width) return;
    if (!p.aiming) p.turnSince = p.clock;
    const nx = P.clamp((at.x - (box.left + box.width / 2)) / Math.max(1, innerWidth / 2), -1, 1);
    const ny = P.clamp((at.y - (box.top + box.height / 2)) / Math.max(1, innerHeight / 2), -1, 1);
    const look = P.lookTarget({ nx, ny, tour: P.easings.easeOutQuint(P.clamp((p.clock - p.turnSince) / P.TURN_TIME)), pointer: true });
    p.engine.setLook({ ...look, yaw: nx * P.YAW_MAX, spin: 0 }, p.clock); p.aiming = true;
  }

  let last = 0, lastCur = null, held = false;
  function tick(ms) {
    requestAnimationFrame(tick);
    const dt = last ? Math.min((ms - last) / 1000, 0.064) : 0; last = ms;
    if (window.__plxSeam || document.hidden || matchMedia('print').matches) return;
    if (document.documentElement.classList.contains('hold')) { if (!held) { held = true; lastCur = null; rest(); } return; }   // the cover waits, still
    held = false;
    const cur = document.querySelector('section.slide.is-cur');
    if (cur && cur !== lastCur) { lastCur = cur; arrive(cur); }
    for (const sl of live()) for (const p of bySlide.get(sl) || []) {
      p.clock += dt;
      if (p.pending && seen(p)) react(p);
      if (p.clock >= p.back) { p.back = Infinity; p.engine.setState('idle', p.clock); p.engine.setExpression(expr((p.mood || moodOf(sl)).e), p.clock); }
      aim(p, ms); draw(p, p.clock);
    }
  }
  requestAnimationFrame(tick);
})();

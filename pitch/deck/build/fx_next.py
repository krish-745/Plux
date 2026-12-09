"""Next era (Fork B). Dawn: the product's 'Exam dawn' palette on the same sky, its glow lifted higher and set in more type.
What isn't built yet is drawn the way the product draws things that haven't developed: a dashed outline with
toner still settling in it (Develop.tsx). Exposes NEXT_BODY, CLOSE_BODY and NEXT_SKY (palette + dial overrides for sky.js)."""
import samples as SMP

icon = SMP.icon

# sky.js: the Next era uses the product's 'Exam dawn' palette (palettes.ts) with a higher crest and more glyphs.
NEXT_SKY = {'palette': ['#0e1a26', '#254b63', '#c58260', '#f5d0a9'], 'crest': 0.88, 'TH': 0.34, 'scale': 0.36}


def pair(label_a, a, label_b, b, mx, fmt, lower_better=True):
    """Two thin bars: Plux vs the yardstick, so the number is read against something."""
    wa, wb = a / mx * 100, b / mx * 100
    return (f'<div class="nx-pair"><div class="nx-pr us"><span>{label_a}</span><div class="nx-tr"><i style="width:{wa:.1f}%"></i></div><b>{fmt(a)}</b></div>'
            f'<div class="nx-pr"><span>{label_b}</span><div class="nx-tr"><i style="width:{wb:.1f}%"></i></div><b>{fmt(b)}</b></div></div>')


f3 = lambda v: f'{v:.3f}'
pc = lambda v: f'{v:g}%'
ITEMS = [
    ('sprout', 'Cold start', 'Day one is a guess.', '0.539',
     'How wrong Plux’s guesses are before the student has answered anything. Lower is better, and a coin flip scores 0.540.',
     pair('Plux, before any answer', 0.539, 'Coin flip', 0.540, 0.6, f3),
     'A short placement check before the first plan.'),
    ('cycle', 'Forgetting', 'Some students barely forget.', '0.551',
     'How wrong the memory model is about review answers. A flat guess that ignores time scores slightly better, 0.544.',
     pair('Memory model', 0.551, 'Flat guess', 0.544, 0.6, f3),
     'The nightly guard refuses weights that switch forgetting off.'),
    ('scan', 'Transcripts', 'Blurry photos break reading.', '27.5%',
     'Fields read right from a heavily blurred photo. On a clean transcript it’s every field.',
     pair('Blurred photo', 27.5, 'Clean transcript', 100, 100, pc),
     'Ask for a re-take instead of guessing.'),
]

NEXT_BODY = '<div class="nx2">' + ''.join(f'''<div class="nx2-col">
  <div class="nx2-k">{icon(ic, 24, 2.5)}<span>{k}</span></div>
  <div class="nx2-t">{t}</div>
  <div class="nx2-n">{n}</div>
  <div class="nx2-c">{c}</div>
  {bars}
  <div class="nx2-fix"><div class="nx2-dither" aria-hidden="true"></div><div class="nx2-fk">Our fix</div><div class="nx2-ft">{fx}</div></div>
</div>''' for ic, k, t, n, c, bars, fx in ITEMS) + '</div>'

STATS = [('17,147', 'practice questions, each tied to skills'), ('99%', 'of answer keys pass an independent check'),
         ('3.3%', 'of Plux proofs didn’t hold up on new questions'), ('169/169', 'plans keep every institute rule')]

CLOSE_BODY = ('<div class="nclose">'
              '<video class="nclose-drift" src="assets/ascii/today-drift-wordmark.mp4" poster="assets/ascii/today-drift-wordmark-poster.webp" autoplay muted loop playsinline aria-hidden="true"></video>'
              '<div class="nclose-card"><img src="assets/brand/mascot.svg" alt="" class="nclose-m">'
              '<div><div class="nclose-k">Our north star</div>'
              '<div class="nclose-t">Every student knows their next step and can prove they’re getting there.</div>'
              '<div class="nclose-f">Measured as readiness gained per student per week.</div></div></div>'
              '<div class="nclose-stats">' + ''.join(f'<div><div class="ncl-n">{n}</div><div class="ncl-c">{c}</div></div>' for n, c in STATS) + '</div>'
              '</div>')

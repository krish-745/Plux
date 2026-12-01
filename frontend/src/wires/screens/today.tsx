/*
 * Today, round 2 (PRD 7.1, HOME-01..09).
 * The student: a tired second-year with about 20 minutes after class (Riya, students.md 6.1).
 * What they should see first and feel: one small step sized to their time, and "I'm not behind".
 * Everything else (changes, the hand, what's coming) waits until they reach for it.
 * Desk 1 and Desk 2 are decluttered Desks; Table, Ritual and Deck are three different bets.
 */
import { useEffect, useState, type ReactNode } from 'react'
import './today.css'
import { D, Dots, In, Pin, Plux, Tile, type CardState, type Screen } from '../kit'

const MINS = [5, 10, 30] as const
type Min = (typeof MINS)[number]
const STEP: Record<Min, { what: string; why: string; card: string; s: CardState }> = {
  5: { what: 'Five timed array questions', why: 'Friday’s CS 201 quiz is timed, and the clock is where you slip.', card: 'Arrays', s: 'proven' },
  10: { what: 'Keep your Recursion card', why: 'It fades in 2 days, and Search trees and Graphs both stand on it.', card: 'Recursion', s: 'fading' },
  30: { what: 'Recursion, then four past papers', why: 'Keeps the card and turns it into quiz-ready proof.', card: 'Recursion', s: 'fading' },
}
const g = (px: number) => ({ ['--g' as string]: `${px}px` })

function Time({ m, set }: { m: Min; set: (m: Min) => void }) {
  return (
    <div className="td-time" role="radiogroup" aria-label="How long have you got?">
      {MINS.map((x) => <button key={x} role="radio" aria-checked={x === m} onClick={() => set(x)}>{x} min</button>)}
    </div>
  )
}

/* ── 1 Desk 1 ─ the step on the left; on the right, changes as one stacked deck that fans open on hover ── */
function Desk1() {
  const [m, setM] = useState<Min>(10)
  const [open, setOpen] = useState(false)
  const s = STEP[m]
  return (
    <div className="page dsk1">
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 340px', gap: 80, alignItems: 'start', marginTop: 40 }}>
        <div className="col" style={g(56)}>
          <In i={0} className="row" style={g(16)}><span className="s soft">How long have you got?</span><Time m={m} set={setM} /></In>
          <In i={1} className="row" style={{ ...g(40), alignItems: 'flex-end' }}>
            <div key={s.card} className="td-swap"><Tile t={s.card} s={s.s} n={2} big /></div>
            <div key={m} className="col td-swap" style={{ ...g(14), maxWidth: 440, paddingBottom: 8 }}>
              <h1 className="d2">{s.what}</h1>
              <p className="b soft">{s.why}</p>
              <div className="row" style={{ ...g(8), marginTop: 16 }}>
                <button className="btn pri lg">Start · {m} min</button>
                <button className="btn txt">Something else</button>
              </div>
            </div>
          </In>
          <In i={3} className="col" style={g(14)}>
            <span className="c">Your hand, fading first</span>
            <div className="td-hand">{D.hand.map((h) => <Tile key={h.t} t={h.t} s={h.s} n={h.n} />)}</div>
          </In>
        </div>
        <div className="col" style={g(40)}>
          <In i={2} className="col" style={g(14)}>
            <div className="row between"><h2 className="h3">Since yesterday</h2><button className="btn txt" onClick={() => setOpen((o) => !o)}>{open ? 'Stack' : 'See all 3'}</button></div>
            <div className="td-deck" data-open={open ? '' : undefined} onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
              {D.changes.map((c) => (
                <div key={c.what} className="card tight" style={{ background: c.state === 'proposed' ? 'var(--w-3)' : 'var(--w-2)' }}>
                  <div className="col" style={g(4)}>
                    <span className="h3">{c.what}</span>
                    <span className="c">{c.why}</span>
                    <div className="row td-more" style={{ ...g(4), marginTop: 6 }}>
                      {c.state === 'proposed' ? <><button className="btn sec sm">Approve</button><button className="btn txt">Not this</button></> : <><span className="c">Done by Plux</span><button className="btn txt">Undo</button></>}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </In>
          <In i={4} className="col" style={g(10)}>
            <div className="row between hair" style={{ paddingTop: 14 }}><span className="s">Tonight</span><span className="c">2 cards · 8 min</span></div>
            <div className="row between hair" style={{ paddingTop: 14 }}><span className="s">Fri</span><span className="c">CS 201 quiz</span></div>
            <div className="row between hair" style={{ paddingTop: 14 }}><span className="s">{D.aim}</span><span className="c num">{D.ready}% ready</span></div>
          </In>
        </div>
      </div>
      <Pin n={1} float style={{ right: 40, top: 76 }}>Changes are one object, not three: a stack that fans out when you reach for it. The hand rests dim until hovered.</Pin>
    </div>
  )
}

/* ── 2 Desk 2 ─ the first screen is only the step; scrolling folds it into a bar and the desk rises in ── */
function Desk2() {
  const [m, setM] = useState<Min>(10)
  const [folded, setFolded] = useState(false)
  const [seen, setSeen] = useState(false)
  const s = STEP[m]
  useEffect(() => {
    const on = () => {
      setFolded(window.scrollY > 120)
      if (window.scrollY > 60) setSeen(true)
    }
    on()
    window.addEventListener('scroll', on, { passive: true })
    return () => window.removeEventListener('scroll', on)
  }, [])
  return (
    <div className="page" style={{ maxWidth: 1040, paddingBottom: 320 }}>
      <div className="d2-hero" data-folded={folded ? '' : undefined}>
        <div className="row between" style={{ alignItems: 'center' }}>
          <h1 className="d1 d2-title" key={m} style={{ maxWidth: 820 }}>{s.what}</h1>
          <div className="row d2-mini" style={g(8)}><span className="c">{m} min</span><button className="btn pri sm">Start</button></div>
        </div>
        <div className="d2-big">
          <div>
            <div className="row" style={{ ...g(64), alignItems: 'flex-start', paddingTop: 32, maxWidth: 860 }}>
              <div className="col grow" style={g(28)}>
                <p className="b soft" style={{ fontSize: 19, maxWidth: 520 }}>{s.why}</p>
                <div className="row" style={g(16)}>
                  <button className="btn pri lg">Start</button>
                  <Time m={m} set={setM} />
                </div>
              </div>
              <div key={s.card} className="td-swap" style={{ transform: 'rotate(3deg)' }}><Tile t={s.card} s={s.s} n={2} w={180} /></div>
            </div>
            <div style={{ marginTop: 72 }}><span className="d2-cue">3 things changed since yesterday</span></div>
          </div>
        </div>
      </div>

      <section className="d2-reveal" data-seen={seen ? '' : undefined} style={{ marginTop: 72 }}>
        <h2 className="h1" style={{ marginBottom: 24 }}>While you were away</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16 }}>
          {D.changes.map((c) => (
            <div key={c.what} className="col" style={{ ...g(8), padding: '20px 0', borderTop: `1px solid ${c.state === 'proposed' ? 'var(--w-text)' : 'var(--w-line-2)'}` }}>
              <span className="h3">{c.what}</span>
              <span className="c">{c.why}</span>
              <div className="row" style={{ ...g(4), marginTop: 8 }}>{c.state === 'proposed' ? <><button className="btn sec sm">Approve</button><button className="btn txt">Not this</button></> : <button className="btn txt" style={{ paddingLeft: 0 }}>Undo</button>}</div>
            </div>
          ))}
        </div>
      </section>
      <section className="d2-reveal" data-seen={seen ? '' : undefined} style={{ marginTop: 96, transitionDelay: '120ms' }}>
        <div className="row between" style={{ marginBottom: 24 }}><h2 className="h1">Your hand</h2><span className="c">{D.aim} · {D.ready}% ready, likely {D.likely} by August 2027</span></div>
        <div className="row" style={g(16)}>{D.hand.map((h) => <Tile key={h.t} t={h.t} s={h.s} n={h.n} w={160} />)}</div>
      </section>
      <Pin n={1} float style={{ right: 40, top: 76 }}>Scroll is the disclosure: the step folds into a sticky bar (Start stays one click away) and the desk rises in underneath.</Pin>
    </div>
  )
}

/* ── 3 Table ─ the hand lies fanned on the desk; play a card into the slot and it becomes the step ── */
const TABLE_STEP: Record<string, { what: string; why: string; min: number }> = {
  Recursion: { what: 'Keep Recursion', why: 'Fades in 2 days. Search trees and Graphs stand on it.', min: 10 },
  'Search trees': { what: 'Finish Search trees', why: 'Halfway there: one walk-through and one check left.', min: 10 },
  Arrays: { what: 'Five timed array questions', why: 'Proven, but Friday’s quiz is timed.', min: 5 },
  Scheduling: { what: 'Round robin, one more set', why: '3 of 5 on the last set; two slips, both timed.', min: 10 },
  'Code review': { what: 'Review a real pull request', why: 'Proven. Worth it only with 30 minutes free.', min: 30 },
}
function Table() {
  const [played, setPlayed] = useState('Recursion')
  const rest = D.hand.filter((h) => h.t !== played)
  const step = TABLE_STEP[played]!
  const fanPos = (i: number) => {
    const k = i - (rest.length - 1) / 2
    return `translate(${600 - 75 + k * 116}px, ${470 + Math.abs(k) * 16}px) rotate(${k * 7}deg)`
  }
  return (
    <div className="page" style={{ paddingTop: 88, paddingBottom: 0 }}>
      <div className="tb-stage">
        <div className="tb-slot">Play a card here</div>
        <div className="tb-note" style={{ left: 40, top: 40, transform: 'rotate(-2deg)' }}>
          <p className="s">Moved Graphs after Search trees</p>
          <div className="row between" style={{ marginTop: 8 }}><span className="c">Plux · yesterday</span><button className="btn txt sm" style={{ height: 24 }}>Undo</button></div>
        </div>
        <div className="tb-note" style={{ left: 56, top: 158, transform: 'rotate(1.5deg)', background: 'var(--w-4)' }}>
          <p className="s">Add a timed-sets block on Thursdays?</p>
          <div className="row" style={{ ...g(4), marginTop: 8 }}><button className="btn pri sm" style={{ height: 28 }}>Yes</button><button className="btn txt sm" style={{ height: 24 }}>Not this</button></div>
        </div>
        <div className="tb-note" style={{ left: 36, top: 282, transform: 'rotate(-1deg)', width: 200 }}>
          <p className="s">Fri · CS 201 quiz</p><p className="c">Trees and heaps</p>
        </div>

        <div className="tb-step" key={played}>
          <div className="col td-swap" style={g(14)}>
            <h1 className="d2">{step.what}</h1>
            <p className="b soft" style={{ maxWidth: 400 }}>{step.why}</p>
            <div className="row" style={{ ...g(10), marginTop: 12 }}>
              <button className="btn pri lg">Start · {step.min} min</button>
              <span className="c">or pick another card from your hand</span>
            </div>
          </div>
        </div>

        {D.hand.map((h) => {
          const isPlayed = h.t === played
          const i = rest.findIndex((r) => r.t === h.t)
          return (
            <button
              key={h.t}
              className="tb-card"
              data-played={isPlayed ? '' : undefined}
              aria-label={isPlayed ? `${h.t}, in play` : `Play ${h.t}`}
              onClick={() => setPlayed(h.t)}
              style={{ transform: isPlayed ? 'translate(405px, 126px) scale(1.333) rotate(0deg)' : fanPos(i), zIndex: isPlayed ? 10 : i + 1 }}
              onMouseEnter={(e) => { if (!isPlayed) e.currentTarget.style.transform = fanPos(i) + ' translateY(-28px)' }}
              onMouseLeave={(e) => { if (!isPlayed) e.currentTarget.style.transform = fanPos(i) }}
            >
              <Tile t={h.t} s={h.s} n={h.n} />
            </button>
          )
        })}
      </div>
      <Pin n={1} float style={{ right: 40, top: 76 }}>Plux has already played its pick; tap any card in the fan to swap it in. The notes on the left are what changed, stuck where you’ll see them.</Pin>
    </div>
  )
}

/* ── 4 Ritual ─ Plux runs a one-minute opener: your time, one recall question, then the card turns over ── */
function Ritual() {
  const [beat, setBeat] = useState(0)
  const [m, setM] = useState<Min>(10)
  const [picked, setPicked] = useState<number | null>(null)
  const right = picked === 0
  const say = ['Evening. How long have you got?', 'Before we start, one from memory.', right ? 'Right first try. That counts.' : 'Close. It’s the base case. We’ll fix that now.']
  return (
    <div className="page" style={{ maxWidth: 880, minHeight: '100dvh', display: 'flex', flexDirection: 'column', paddingTop: 120 }}>
      <div className="row between" style={{ marginBottom: 56 }}>
        <div className="row" style={g(14)}>
          <Plux size={48} />
          <p key={`${beat}-${picked}`} className="h2 td-swap">{say[beat]}</p>
        </div>
        <div className="rt-dots" aria-label={`Step ${beat + 1} of 3`}>{[0, 1, 2].map((i) => <i key={i} data-on={i <= beat ? '' : undefined} />)}</div>
      </div>

      {beat === 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16 }}>
          {([[5, 'A quick one', 'Five timed questions'], [10, 'One card', 'Keep Recursion'], [30, 'A proper session', 'Recursion and four past papers']] as const).map(([x, a, b], i) => (
            <In key={x} i={i}>
              <button className="rt-time" onClick={() => (setM(x), setBeat(1))}>
                <span className="d1 num">{x}<span className="h2 soft"> min</span></span>
                <span className="col" style={g(2)}><span className="h3">{a}</span><span className="c">{b}</span></span>
              </button>
            </In>
          ))}
        </div>
      )}

      {beat === 1 && (
        <div className="col" style={g(24)}>
          <In i={0}><h1 className="d2" style={{ maxWidth: 720 }}>{D.warmup.q}</h1></In>
          <In i={1} style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
            {D.warmup.opts.map((o, i) => (
              <button key={o} className="rt-opt" onClick={() => { setPicked(i); window.setTimeout(() => setBeat(2), 450) }} style={{ background: picked === i ? 'var(--w-hi)' : undefined, color: picked === i ? 'var(--w-hi-ink)' : undefined, opacity: picked !== null && picked !== i ? 0.4 : 1 }}>
                <span className="h3">{o}</span>
              </button>
            ))}
          </In>
          <In i={2}><button className="btn txt" style={{ paddingLeft: 0 }} onClick={() => setBeat(2)}>I’d rather just start</button></In>
        </div>
      )}

      {beat === 2 && (
        <div className="col" style={g(40)}>
          <div className="row" style={{ ...g(40), alignItems: 'center' }}>
            <div className="rt-flip"><Tile t={STEP[m].card} s={STEP[m].s} n={right ? 3 : 2} big /></div>
            <div className="col" style={g(14)}>
              <h1 className="d2">{STEP[m].what}</h1>
              <p className="b soft" style={{ maxWidth: 420 }}>{STEP[m].why}</p>
              <div className="row" style={{ ...g(8), marginTop: 12 }}><button className="btn pri lg">Start · {m} min</button><button className="btn txt" onClick={() => (setBeat(0), setPicked(null))}>Start over</button></div>
            </div>
          </div>
          <div className="row rt-say" style={{ ...g(14), padding: '18px 0', borderTop: '1px solid var(--w-line)' }}>
            <Plux size={28} />
            <p className="s grow">While you were away I moved Graphs after Search trees: you missed two tree checks.</p>
            <button className="btn txt">Undo</button>
            <button className="btn sec sm">1 more waiting</button>
          </div>
        </div>
      )}
      <Pin n={1} float style={{ right: 40, top: 76 }}>A ritual, not a page: time first, one recall (think before reveal), then the card turns over. Changes arrive last, in Plux’s voice.</Pin>
    </div>
  )
}

/* What a change looks like as an object, so a change card is never just a sentence */
function ChangeArt({ kind }: { kind: 'order' | 'week' | 'map' }) {
  const box = { flex: 1, marginTop: 20, borderRadius: 16, background: 'var(--w-2)', display: 'grid', placeItems: 'center' } as const
  if (kind === 'order') return (
    <div style={box}><div className="row" style={g(14)}><Tile t="Search trees" s="progress" n={1} w={96} /><span className="h2 faint">→</span><Tile t="Graphs" s="new" n={0} w={96} /></div></div>
  )
  if (kind === 'week') return (
    <div style={box}><div className="row" style={g(6)}>{['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((d, i) => (
      <div key={i} className="col" style={{ ...g(6), alignItems: 'center' }}><span className="c">{d}</span><span style={{ width: 34, height: 64, borderRadius: 10, background: i === 3 ? 'var(--w-hi)' : 'var(--w-3)' }} /></div>
    ))}</div></div>
  )
  return (
    <div style={box}><div className="row" style={g(10)}><span className="tag" style={{ height: 32, fontSize: 14 }}>CS 201</span><span className="h2 faint">→</span><Tile t="Databases" s="new" n={0} w={96} /></div></div>
  )
}

/* ── 5 Deck ─ everything Today holds is one pile of cards; deal through it, the step is always on top first ── */
type DeckItem = { id: string; toc: string; body: (next: () => void) => ReactNode }
function Deck() {
  const [m, setM] = useState<Min>(10)
  const [idx, setIdx] = useState(0)
  const [done, setDone] = useState<string[]>([])
  const s = STEP[m]
  const next = () => setIdx((i) => Math.min(i + 1, items.length - 1))
  const items: DeckItem[] = [
    { id: 'step', toc: 'Your step', body: () => (
      <>
        <div className="row between"><Time m={m} set={setM} /><Dots n={2} /></div>
        <div className="dk-art" />
        <div key={m} className="col td-swap" style={{ ...g(12), marginTop: 20 }}>
          <h1 className="d2">{s.what}</h1>
          <p className="s soft">{s.why}</p>
        </div>
        <div className="row" style={{ ...g(8), marginTop: 24 }}><button className="btn pri lg">Start · {m} min</button><button className="btn txt" onClick={next}>Not now</button></div>
      </>
    ) },
    ...D.changes.map((c) => ({ id: c.what, toc: c.state === 'proposed' ? 'Thursday block?' : c.what.startsWith('Moved') ? 'Graphs moved' : 'CS 201 counts', body: (nx: () => void) => (
      <>
        <span className="c">{c.state === 'proposed' ? 'Plux asks' : 'Plux did this yesterday'}</span>
        <ChangeArt kind={c.state === 'proposed' ? 'week' : c.what.startsWith('Moved') ? 'order' : 'map'} />
        <div className="col" style={{ ...g(12), marginTop: 20 }}>
          <h2 className="h1">{c.what}</h2>
          <p className="s soft">{c.why}</p>
        </div>
        <div className="row" style={{ ...g(8), marginTop: 24 }}>
          {c.state === 'proposed'
            ? <><button className="btn sec" onClick={() => (setDone((d) => [...d, c.what]), nx())}>Approve</button><button className="btn txt" onClick={nx}>Not this</button></>
            : <><button className="btn sec" onClick={nx}>Fine</button><button className="btn txt" onClick={() => (setDone((d) => [...d, c.what]), nx())}>Undo</button></>}
        </div>
      </>
    ) })),
    { id: 'tonight', toc: 'Tonight', body: (nx) => (
      <>
        <span className="c">Tonight</span>
        <div className="row" style={{ ...g(10), marginTop: 28 }}><Tile t="Arrays" s="proven" n={4} w={120} /><Tile t="Code review" s="proven" n={3} w={120} /></div>
        <div className="col" style={{ ...g(8), marginTop: 'auto' }}><h2 className="h1">2 cards to review, 8 min</h2><p className="s soft">Then Friday’s quiz is the next thing on the calendar.</p></div>
        <div className="row" style={{ marginTop: 24 }}><button className="btn sec" onClick={nx}>Remind me at 9</button></div>
      </>
    ) },
  ]
  const pos = (i: number) => (i < idx ? 'gone' : i - idx > 2 ? 'far' : String(i - idx))
  return (
    <div className="page" style={{ paddingTop: 112 }}>
      <div style={{ display: 'grid', gridTemplateColumns: '220px 420px 1fr', gap: 80, alignItems: 'start', justifyContent: 'center' }}>
        <In i={1} className="col dk-toc" style={{ ...g(2), paddingTop: 8 }}>
          {items.map((it, i) => (
            <button key={it.id} data-on={i === idx ? '' : undefined} data-done={done.includes(it.id) ? '' : undefined} onClick={() => setIdx(i)}>
              <span className="num" style={{ width: 14 }}>{i + 1}</span>{it.toc}
            </button>
          ))}
        </In>
        <In i={0}>
          <div className="dk-pile">
            {items.map((it, i) => (
              <div key={it.id} className="dk-card" data-pos={pos(i)} aria-hidden={i !== idx}>{it.body(next)}</div>
            ))}
          </div>
        </In>
        <In i={2} className="col" style={{ ...g(6), paddingTop: 8 }}>
          <span className="s">5 cards today · 1 needs you</span>
          <span className="c num" style={{ marginTop: 16 }}>{D.aim}</span>
          <span className="c num">{D.ready}% ready · likely {D.likely} by August 2027</span>
          {idx > 0 && <button className="btn txt td-swap" style={{ paddingLeft: 0, marginTop: 12, alignSelf: 'flex-start' }} onClick={() => setIdx(0)}>Back to your step</button>}
        </In>
      </div>
      <Pin n={1} float style={{ right: 40, top: 76 }}>One object type for everything: the step, Plux’s changes and tonight’s reviews are all cards in one pile. Dealing through it is the whole interaction.</Pin>
    </div>
  )
}

export const today: Screen = {
  id: 'today',
  label: 'Today',
  tab: 'Today',
  variants: [
    { name: 'Desk 1', axis: 'the step leads; changes are one stack that fans on hover; the hand rests dim', render: () => <Desk1 /> },
    { name: 'Desk 2', axis: 'the first screen is only the step; scroll folds it into a bar and the desk rises in', render: () => <Desk2 /> },
    { name: 'Table', axis: 'spatial: your hand fanned on a desk, play a card into the slot', render: () => <Table /> },
    { name: 'Ritual', axis: 'sequence: time, one recall, then the card turns over; Plux leads', render: () => <Ritual /> },
    { name: 'Deck', axis: 'one object type: every Today item is a card in one pile you deal through', render: () => <Deck /> },
  ],
}


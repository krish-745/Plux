/*
 * You (PRD 7.4), round 2. Its job: show the student their own model, and let them correct it.
 * Must carry: what I know about you with source, strength, Edit and Forget (YOU-01); proof per branch and by day (02);
 * observations as behaviour, never labels (03); contest a card (04); voice (05). Never a diagnosis (06).
 * The product lead picked round 1's Evidence. Two variants push it further; three ask a different question:
 *   Ledger     proof leads, and every proof opens: scrub a day, filter a branch, contest a card in place
 *   Still true proof on the left, the model as a stack you work through on the right
 *   Specimen   you as one card, labelled by Plux like a diagram, each label pointing at where it came from
 *   Mirror     what you said beside what Plux saw, with the verdict in the gutter
 *   Semester   the model as a history: a term of days, and each belief pinned to the day it was learned
 */
import { useState } from 'react'
import { Bar, Dots, In, Ph, Pin, Plux, Tile, type CardState, type Screen } from '../kit'
import './you.css'

/* ── Sample data: the /mvp seed's student, aiming at Backend engineer ───────────────────────── */
const KNOW = [
  { k: 'Goal', v: 'Backend engineer at a product company, by August 2027', src: 'You said, 3 Nov', n: 4, day: 5 },
  { k: 'Why', v: 'I like building the parts nobody sees but everyone uses', src: 'You said in onboarding', n: 4, day: 0 },
  { k: 'Best time', v: 'After class, around 20 minutes', src: 'From 14 sessions', n: 3, day: 14 },
  { k: 'Watch out for', v: 'Turns left too early in tree problems', src: 'From 6 checks', n: 2, day: 21 },
]
const NOTICED = [
  { v: 'You’ve skipped the last three Graphs sessions.', src: 'From your last 3 plans' },
  { v: 'You ask for the walk-through before trying on tree problems.', src: 'From 5 Board sessions' },
  { v: 'You get more right before 9 pm: 8 in 10, against 5 in 10 later.', src: 'From 40 answers' },
]
type Branch = 'Data structures' | 'Systems' | 'Building' | 'Interviews'
const BRANCHES: { b: Branch; v: number; of: string }[] = [
  { b: 'Data structures', v: 50, of: '2 of 4' },
  { b: 'Systems', v: 15, of: '0 of 3' },
  { b: 'Building', v: 50, of: '1 of 2' },
  { b: 'Interviews', v: 0, of: '0 of 2' },
]
const CARDS: { t: string; s: CardState; n: number; why: string; b: Branch }[] = [
  { t: 'Arrays', s: 'proven', n: 4, why: 'Solved alone, 3 times', b: 'Data structures' },
  { t: 'Recursion', s: 'fading', n: 2, why: 'Last proof 12 days ago', b: 'Data structures' },
  { t: 'Search trees', s: 'progress', n: 1, why: 'Needed the walk-through', b: 'Data structures' },
  { t: 'Graphs', s: 'new', n: 0, why: 'Not tested yet', b: 'Data structures' },
  { t: 'Scheduling', s: 'progress', n: 1, why: '3 of 5 on the last set', b: 'Systems' },
  { t: 'Databases', s: 'new', n: 0, why: 'No course taken yet', b: 'Systems' },
  { t: 'Code review', s: 'proven', n: 3, why: 'Sure and right, twice', b: 'Building' },
  { t: 'A deployed project', s: 'new', n: 0, why: 'Not started', b: 'Building' },
  { t: 'Timed sets', s: 'new', n: 0, why: 'Not started', b: 'Interviews' },
]

/* 28 days ending today (Tue 1 Dec). Each day: how many proofs, and which. */
const HEAT = [0, 1, 0, 2, 0, 0, 1, 1, 0, 3, 1, 0, 0, 0, 2, 1, 0, 1, 2, 0, 1, 0, 2, 3, 1, 0, 1, 2]
const POOL = [
  { t: 'Arrays', how: 'Right first try, no hints' },
  { t: 'Code review', how: 'Explained it back, graded 3 times' },
  { t: 'Recursion', how: 'Right after one nudge' },
  { t: 'Scheduling', how: '3 of 5 on a timed set' },
  { t: 'Search trees', how: 'Right after the walk-through' },
]
const dayDate = (i: number, of = 28) => {
  const d = new Date(2026, 11, 1)
  d.setDate(d.getDate() - (of - 1 - i))
  return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
}
const proofsOn = (i: number, n: number) => Array.from({ length: n }, (_, j) => POOL[(i * 3 + j * 2) % POOL.length]!)

const VOICES = ['Warm', 'Crisp', 'Strict'] as const
const VOICE_SAMPLE: Record<(typeof VOICES)[number], string> = {
  Warm: '“Nearly. You turned left at 3; try the right side.”',
  Crisp: '“Wrong turn at 3. Right side.”',
  Strict: '“No. Check the comparison at 3 before you move.”',
}
function Voice({ sample }: { sample?: boolean }) {
  const [v, setV] = useState<(typeof VOICES)[number]>('Warm')
  return (
    <div className="col" style={{ ['--g' as string]: '10px' }}>
      <div className="row" style={{ ['--g' as string]: '6px' }} role="radiogroup" aria-label="Plux’s voice">
        <span className="s soft" style={{ marginRight: 6, whiteSpace: 'nowrap' }}>Plux’s voice</span>
        {VOICES.map((x) => <button key={x} className="chip" role="radio" aria-checked={x === v} data-on={x === v ? '' : undefined} onClick={() => setV(x)}>{x}</button>)}
      </div>
      {sample && <p key={v} className="c yu-swap">{VOICE_SAMPLE[v]}</p>}
    </div>
  )
}

/* One belief: value, source and strength, with Edit and Forget that work in place */
function Belief({ r, compact }: { r: (typeof KNOW)[number]; compact?: boolean }) {
  const [mode, setMode] = useState<'view' | 'edit' | 'gone'>('view')
  const [val, setVal] = useState(r.v)
  return (
    <div className="yu-row col hair" data-gone={mode === 'gone' ? '' : undefined} style={{ padding: compact ? '10px 0' : '14px 0', ['--g' as string]: '4px' }}>
      <div className="row between"><span className="c">{r.k}</span><Dots n={mode === 'gone' ? 0 : r.n} /></div>
      {mode === 'edit' ? (
        <form className="row yu-pop" style={{ ['--g' as string]: '6px' }} onSubmit={(e) => (e.preventDefault(), setMode('view'))}>
          <input className="yu-input" value={val} onChange={(e) => setVal(e.target.value)} autoFocus aria-label={r.k} />
          <button className="btn sec sm" type="submit">Save</button>
        </form>
      ) : (
        <span className="s yu-val">{val}</span>
      )}
      <div className="row c" style={{ ['--g' as string]: '6px' }}>
        <span className="grow">{mode === 'gone' ? 'Forgotten. Out of every chat, summary and plan.' : val !== r.v ? 'You corrected this' : r.src}</span>
        <span className="yu-acts">
          {mode === 'gone' ? <button className="btn txt" style={{ height: 24 }} onClick={() => setMode('view')}>Undo</button> : (
            <>
              <button className="btn txt" style={{ height: 24 }} onClick={() => setMode('edit')}>Edit</button>
              <button className="btn txt" style={{ height: 24 }} onClick={() => setMode('gone')}>Forget</button>
            </>
          )}
        </span>
      </div>
    </div>
  )
}

/* An observation: behaviour, with its source, which the student can dismiss or correct */
function Noticed({ o }: { o: (typeof NOTICED)[number] }) {
  const [st, setSt] = useState<'open' | 'dismissed' | 'fixing' | 'fixed'>('open')
  if (st === 'dismissed') return <p className="c yu-swap">Dismissed. I won’t use it. <button className="btn txt" style={{ height: 24 }} onClick={() => setSt('open')}>Undo</button></p>
  return (
    <div className="yu-row col" style={{ ['--g' as string]: '4px' }}>
      <p className="s">{o.v}</p>
      {st === 'fixing' ? (
        <form className="row yu-pop" style={{ ['--g' as string]: '6px' }} onSubmit={(e) => (e.preventDefault(), setSt('fixed'))}>
          <input className="yu-input" placeholder="What’s really going on?" autoFocus aria-label="Correct this" />
          <button className="btn sec sm" type="submit">Send</button>
        </form>
      ) : (
        <div className="row c" style={{ ['--g' as string]: '6px' }}>
          <span className="grow">{st === 'fixed' ? 'You corrected this' : o.src}</span>
          <span className="yu-acts">
            <button className="btn txt" style={{ height: 24 }} onClick={() => setSt('fixing')}>That’s not it</button>
            <button className="btn txt" style={{ height: 24 }} onClick={() => setSt('dismissed')}>Dismiss</button>
          </span>
        </div>
      )}
    </div>
  )
}

/* A card with its proof line and the contest action (YOU-04) that opens in place */
function ProofCard({ c, w = 156 }: { c: (typeof CARDS)[number]; w?: number }) {
  const [open, setOpen] = useState<null | 'test' | 'wrong' | 'sent'>(null)
  const proven = c.s === 'proven'
  return (
    <div className="col" style={{ ['--g' as string]: '8px', width: w }}>
      <Tile t={c.t} s={c.s} n={c.n} w={w} />
      <span className="c">{c.why}</span>
      {open === null && (
        <button className="btn txt" style={{ paddingLeft: 0, alignSelf: 'flex-start' }} onClick={() => setOpen(proven ? 'wrong' : 'test')}>{proven ? 'This is wrong' : 'I know this'}</button>
      )}
      {open === 'test' && (
        <div className="card tight up yu-pop col" style={{ ['--g' as string]: '8px', padding: 14 }}>
          <span className="s">Three questions, about 2 minutes. Right first try counts as proof.</span>
          <div className="row" style={{ ['--g' as string]: '4px' }}><button className="btn pri sm">Test out</button><button className="btn txt" onClick={() => setOpen(null)}>Not now</button></div>
        </div>
      )}
      {open === 'wrong' && (
        <form className="card tight up yu-pop col" style={{ ['--g' as string]: '8px', padding: 14 }} onSubmit={(e) => (e.preventDefault(), setOpen('sent'))}>
          <span className="s">What’s wrong with it?</span>
          <input className="yu-input" placeholder="I guessed two of those" autoFocus aria-label="What’s wrong" />
          <div className="row" style={{ ['--g' as string]: '4px' }}><button className="btn sec sm" type="submit">Send</button><button className="btn txt" type="button" onClick={() => setOpen(null)}>Cancel</button></div>
        </form>
      )}
      {open === 'sent' && <span className="c yu-swap">Objection noted. I’ll look again.</span>}
    </div>
  )
}

/* The four weeks as a scrubbable grid; hovering or focusing a day selects it */
function HeatGrid({ sel, setSel, cell = 30, gap = 6 }: { sel: number; setSel: (i: number) => void; cell?: number; gap?: number }) {
  const shade = ['var(--w-2)', 'var(--w-4)', '#7a7a7a', 'var(--w-text)']
  return (
    <div className="col" style={{ ['--g' as string]: '6px' }}>
      <div style={{ display: 'grid', gridTemplateColumns: `repeat(7, ${cell}px)`, gap }} role="listbox" aria-label="Proof by day, last four weeks">
        {HEAT.map((h, i) => (
          <button key={i} role="option" aria-selected={i === sel} aria-label={`${dayDate(i)}: ${h} proofs`} className="yu-cell" data-sel={i === sel ? '' : undefined}
            onMouseEnter={() => setSel(i)} onFocus={() => setSel(i)} onClick={() => setSel(i)}
            style={{ width: cell, height: cell, borderRadius: cell / 4, background: shade[h] }} />
        ))}
      </div>
      <div className="row between c" style={{ fontSize: 12 }}><span>{dayDate(0).replace(/^\w+ /, '')}</span><span>Today</span></div>
    </div>
  )
}

function DayReadout({ i, wide }: { i: number; wide?: boolean }) {
  const n = HEAT[i]!
  return (
    <div key={i} className="yu-swap col" style={{ ['--g' as string]: '8px', minHeight: wide ? 0 : 128 }}>
      <div className="row" style={{ ['--g' as string]: '10px' }}><span className="h3">{dayDate(i)}</span><span className="c num">{n === 0 ? 'No proof' : `${n} proof${n > 1 ? 's' : ''}`}</span></div>
      {n === 0 ? <p className="c">A rest day. Nothing faded because of it.</p> : (
        <div className={wide ? 'row wrap' : 'col'} style={{ ['--g' as string]: wide ? '20px' : '6px' }}>
          {proofsOn(i, n).map((p, j) => <div key={j} className="row" style={{ ['--g' as string]: '8px' }}><span className="tag">{p.t}</span><span className="c">{p.how}</span></div>)}
        </div>
      )}
    </div>
  )
}

/* ── 1 · Ledger: Evidence, pushed. Proof leads, and every proof opens. ───────────────────────── */
function Ledger() {
  const [sel, setSel] = useState(27)
  const [br, setBr] = useState<Branch | null>(null)
  const shown = CARDS.filter((c) => (br ? c.b === br : c.s !== 'new')).slice(0, 5)
  return (
    <div className="page" style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 312px', gap: 64, alignItems: 'start' }}>
      <div className="col" style={{ ['--g' as string]: '44px' }}>
        <In i={0} className="col" style={{ ['--g' as string]: '8px' }}>
          <span className="k">Your proof · last 4 weeks</span>
          <h1 className="d2"><span className="num">11</span> things shown, not clicked</h1>
        </In>
        <In i={1} className="row" style={{ ['--g' as string]: '48px', alignItems: 'flex-start' }}>
          <HeatGrid sel={sel} setSel={setSel} />
          <div className="col grow" style={{ ['--g' as string]: '24px' }}>
            <DayReadout i={sel} />
            <div className="col hair" style={{ ['--g' as string]: '4px', paddingTop: 16 }} role="radiogroup" aria-label="Branch">
              {BRANCHES.map((b) => {
                const on = br === b.b
                return (
                  <button key={b.b} role="radio" aria-checked={on} onClick={() => setBr(on ? null : b.b)} className="row" style={{ ['--g' as string]: '16px', height: 34, padding: '0 10px', margin: '0 -10px', borderRadius: 10, background: on ? 'var(--w-2)' : undefined, transition: 'background 150ms' }}>
                    <span className="s" style={{ width: 128, textAlign: 'start', color: on || !br ? 'var(--w-text)' : 'var(--w-faint)' }}>{b.b}</span>
                    <span className="grow"><Bar v={b.v} /></span>
                    <span className="c num" style={{ width: 84, textAlign: 'end' }}>{b.of} proven</span>
                  </button>
                )
              })}
            </div>
          </div>
        </In>
        <In i={2} className="col" style={{ ['--g' as string]: '16px' }}>
          <div className="row between">
            <h2 className="h2">{br ?? 'What I think you know'}</h2>
            {br ? <button className="btn txt" onClick={() => setBr(null)}>All branches</button> : <span className="c">Disagree with one and we check it together</span>}
          </div>
          <div key={br ?? 'all'} className="row yu-swap" style={{ ['--g' as string]: '16px', alignItems: 'flex-start' }}>
            {shown.map((c) => <ProofCard key={c.t} c={c} w={136} />)}
          </div>
        </In>
      </div>
      <In i={3} as="section" className="col" style={{ ['--g' as string]: '32px', position: 'sticky', top: 96 }}>
        <div className="col" style={{ ['--g' as string]: '0px' }}>
          <span className="k" style={{ marginBottom: 6 }}>What I know about you</span>
          {KNOW.map((r) => <Belief key={r.k} r={r} compact />)}
        </div>
        <div className="col" style={{ ['--g' as string]: '14px' }}>
          <span className="k">What I’ve noticed</span>
          {NOTICED.slice(0, 2).map((o) => <Noticed key={o.v} o={o} />)}
        </div>
        <Voice sample />
      </In>
      <Pin n={1} float style={{ left: 40, top: 60 }}>Round 1’s Evidence, made live: hover a day to see what you proved, tap a branch to filter the cards, contest a card where it sits.</Pin>
    </div>
  )
}

/* ── 2 · Still true: proof on the left, the model as a stack you work through ───────────────── */
type Item = { head: string; v: string; src: string; n: number }
const ITEMS: Item[] = [
  ...KNOW.map((r) => ({ head: r.k, v: r.v, src: r.src, n: r.n })),
  ...NOTICED.map((o) => ({ head: 'I’ve noticed', v: o.v, src: o.src, n: 2 })),
]
function StillTrue() {
  const [sel, setSel] = useState(27)
  const [at, setAt] = useState(0)
  const [out, setOut] = useState<{ i: number; how: 'keep' | 'fix' | 'forget' } | null>(null)
  const [log, setLog] = useState<string[]>([])
  const send = (how: 'keep' | 'fix' | 'forget') => {
    if (out) return
    setOut({ i: at, how })
    setLog((l) => [...l, how])
    window.setTimeout(() => { setAt((a) => a + 1); setOut(null) }, 220)
  }
  const done = at >= ITEMS.length
  const kept = log.filter((x) => x === 'keep').length
  return (
    <div className="page" style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 392px', gap: 64, alignItems: 'start' }}>
      <div className="col" style={{ ['--g' as string]: '40px' }}>
        <In i={0} className="col" style={{ ['--g' as string]: '8px' }}>
          <span className="k">Your proof · last 4 weeks</span>
          <h1 className="d2"><span className="num">11</span> things shown, not clicked</h1>
        </In>
        <In i={1} className="col" style={{ ['--g' as string]: '12px' }}>
          <div className="yu-hist" role="listbox" aria-label="Proofs by day">
            {HEAT.map((h, i) => (
              <button key={i} role="option" aria-selected={i === sel} aria-label={`${dayDate(i)}: ${h} proofs`} data-sel={i === sel ? '' : undefined} data-zero={h === 0 ? '' : undefined}
                onMouseEnter={() => setSel(i)} onFocus={() => setSel(i)}>
                <i style={{ height: h === 0 ? 4 : `${(h / 3) * 100}%` }} />
              </button>
            ))}
          </div>
          <div className="row between c"><span>{dayDate(0)}</span><span>Today</span></div>
          <div className="card sunk" style={{ padding: '16px 20px' }}><DayReadout i={sel} wide /></div>
        </In>
        <In i={2} style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: 20, alignItems: 'start' }}>
          {BRANCHES.map((b) => {
            const cs = CARDS.filter((c) => c.b === b.b)
            return (
              <div key={b.b} className="col" style={{ ['--g' as string]: '12px' }}>
                <div className="col" style={{ ['--g' as string]: '6px' }}>
                  <div className="row between"><span className="h3">{b.b}</span></div>
                  <span className="c num">{b.of} proven</span>
                </div>
                <div className="col" style={{ ['--g' as string]: '6px' }}>
                  {cs.map((c) => (
                    <button key={c.t} className="yu-mini" data-state={c.s}>
                      <span className="row between" style={{ ['--g' as string]: '8px' }}><span className="h3" style={{ fontSize: 14 }}>{c.t}</span><Dots n={c.n} /></span>
                      <span className="c">{c.why}</span>
                    </button>
                  ))}
                </div>
              </div>
            )
          })}
        </In>
      </div>
      <In i={3} as="section" className="col" style={{ ['--g' as string]: '20px', position: 'sticky', top: 96 }}>
        <div className="row" style={{ ['--g' as string]: '12px' }}>
          <Plux size={36} />
          <div className="col grow" style={{ ['--g' as string]: '0px' }}><span className="h3">Is this still true?</span><span className="c">What I keep about you, one at a time</span></div>
          <span className="c num">{Math.min(at + 1, ITEMS.length)} of {ITEMS.length}</span>
        </div>
        {done ? (
          <div className="card yu-pop col" style={{ ['--g' as string]: '10px', minHeight: 220 }}>
            <span className="k">All checked</span>
            <h2 className="h1">You kept {kept}, changed {ITEMS.length - kept}.</h2>
            <p className="s soft">Your plan re-checks against the changes. Next check in two weeks, or whenever you like.</p>
            <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => (setAt(0), setLog([]))}>See everything at once</button>
          </div>
        ) : (
          <div className="yu-stack">
            {ITEMS.map((it, i) => {
              const d = i - at
              if (d < 0 || d > 3) return null
              const leaving = out && out.i === i
              return (
                <div key={i} className="yu-sc" data-depth={leaving ? undefined : d === 0 ? undefined : d > 2 ? 'hidden' : String(d)} data-out={leaving ? out.how : undefined} style={{ zIndex: 10 - d }} aria-hidden={d !== 0}>
                  <div className="row between"><span className="k">{it.head}</span><Dots n={it.n} /></div>
                  <p className="h2" style={{ flex: 1 }}>{it.v}</p>
                  <span className="c">{it.src}</span>
                  {d === 0 && (
                    <div className="row" style={{ ['--g' as string]: '6px', marginTop: 4 }}>
                      <button className="btn pri sm" onClick={() => send('keep')}>Still true</button>
                      <button className="btn sec sm" onClick={() => send('fix')}>Correct this</button>
                      <button className="btn txt" onClick={() => send('forget')}>Forget it</button>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
        <div className="row" style={{ ['--g' as string]: '4px' }} aria-hidden>{ITEMS.map((_, i) => <i key={i} style={{ flex: 1, height: 3, borderRadius: 2, background: i < at ? 'var(--w-text)' : 'var(--w-3)', transition: 'background 200ms' }} />)}</div>
        <div className="hair" style={{ paddingTop: 20 }}><Voice /></div>
      </In>
      <Pin n={1} float style={{ left: 40, top: 60 }}>Still true? folded into Evidence: the stack replaces the belief column. Hover a branch’s deck to fan its cards.</Pin>
    </div>
  )
}

/* ── 3 · Specimen: you as one card, labelled by Plux like a diagram ─────────────────────────── */
const CALLS = [
  { k: 'Goal', v: KNOW[0]!.v, src: KNOW[0]!.src, n: 4, x: 0, y: 40, to: [396, 150] },
  { k: 'Why', v: KNOW[1]!.v, src: KNOW[1]!.src, n: 4, x: 0, y: 230, to: [396, 300] },
  { k: 'Best time', v: KNOW[2]!.v, src: KNOW[2]!.src, n: 3, x: 0, y: 420, to: [396, 470] },
  { k: 'Watch out for', v: KNOW[3]!.v, src: KNOW[3]!.src, n: 2, x: 832, y: 40, to: [724, 150] },
  { k: 'I’ve noticed', v: NOTICED[0]!.v, src: NOTICED[0]!.src, n: 2, x: 832, y: 230, to: [724, 300] },
  { k: 'I’ve noticed', v: NOTICED[2]!.v, src: NOTICED[2]!.src, n: 2, x: 832, y: 420, to: [724, 470] },
]
function Specimen() {
  const [hot, setHot] = useState<number | null>(null)
  const [gone, setGone] = useState<number[]>([])
  return (
    <div className="page">
      <In i={0} className="row between" style={{ alignItems: 'flex-end', marginBottom: 24 }}>
        <div className="col" style={{ ['--g' as string]: '6px' }}><span className="k">What I keep about you</span><h1 className="h1">Six things, each with where it came from</h1></div>
        <Voice />
      </In>
      <div className="yu-spec">
        <svg aria-hidden>
          {CALLS.map((c, i) => {
            const left = c.x === 0
            const y = c.y + 34
            return gone.includes(i) ? null : <line key={i} x1={left ? 300 : 820} y1={y} x2={c.to[0]} y2={c.to[1]} data-on={hot === i ? '' : undefined} />
          })}
        </svg>
        <In i={1} style={{ position: 'absolute', left: 396, top: 20, width: 328 }}>
          <div className="card up" style={{ height: 540, borderRadius: 28, padding: 20, display: 'flex', flexDirection: 'column', gap: 14 }}>
            <Ph label="Your colour and shape" h={220} style={{ borderRadius: 18 }} />
            <div className="col" style={{ ['--g' as string]: '2px' }}><span className="h2">Backend engineer</span><span className="c">By August 2027 · 34% ready</span></div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
              {[['11', 'proofs'], ['6', 'days running'], ['340', 'points']].map(([a, b]) => <div key={b} className="card sunk tight" style={{ padding: 10 }}><div className="h2 num">{a}</div><div className="c">{b}</div></div>)}
            </div>
            <div className="col" style={{ ['--g' as string]: '8px', marginTop: 'auto' }}>
              {BRANCHES.map((b) => <div key={b.b} className="row" style={{ ['--g' as string]: '10px' }}><span className="c" style={{ width: 108 }}>{b.b}</span><span className="grow"><Bar v={b.v} /></span></div>)}
            </div>
          </div>
        </In>
        {CALLS.map((c, i) => (
          <In key={i} i={2 + i} style={{ position: 'absolute', left: c.x, top: c.y }}>
            <div className="yu-call yu-row" style={{ position: 'static', textAlign: c.x === 0 ? 'end' : 'start' }} data-gone={gone.includes(i) ? '' : undefined}
              onMouseEnter={() => setHot(i)} onMouseLeave={() => setHot(null)} onFocus={() => setHot(i)} onBlur={() => setHot(null)}>
              <div className="row" style={{ ['--g' as string]: '8px', justifyContent: c.x === 0 ? 'flex-end' : 'flex-start' }}><span className="k">{c.k}</span><Dots n={gone.includes(i) ? 0 : c.n} /></div>
              <p className="s yu-val" style={{ marginTop: 6 }}>{c.v}</p>
              <div className="row c" style={{ ['--g' as string]: '4px', marginTop: 6, justifyContent: c.x === 0 ? 'flex-end' : 'flex-start' }}>
                <span>{gone.includes(i) ? 'Forgotten' : c.src}</span>
                <span className="yu-acts">
                  {gone.includes(i)
                    ? <button className="btn txt" style={{ height: 24 }} onClick={() => setGone((g) => g.filter((x) => x !== i))}>Undo</button>
                    : <><button className="btn txt" style={{ height: 24 }}>Edit</button><button className="btn txt" style={{ height: 24 }} onClick={() => setGone((g) => [...g, i])}>Forget</button></>}
                </span>
              </div>
            </div>
          </In>
        ))}
      </div>
      <Pin n={1} float style={{ left: 40, top: 60 }}>The model as labels on a specimen: hover one and its line lights to the part of you it describes. Contest lives on each card’s own page.</Pin>
    </div>
  )
}

/* ── 4 · Mirror: what you said, what I saw, and the verdict between ─────────────────────────── */
type Verdict = 'match' | 'clash' | 'none' | 'better' | 'fading' | 'yours'
const VERDICT: Record<Verdict, string> = { match: 'Matches', clash: 'Doesn’t match', none: 'Not shown yet', better: 'Better than you said', fading: 'Fading', yours: 'Only you know' }
const MIRROR: { said: string; when: string; saw: string; src: string; v: Verdict; act?: [string, string?] }[] = [
  { said: 'Backend engineer at a product company, by August 2027', when: 'Your goal · 3 Nov', saw: '34% ready now. At 6 hours a week, likely 61–74% by then.', src: 'From 11 proofs', v: 'match' },
  { said: 'I study best in the evenings', when: 'Onboarding', saw: 'You get 8 in 10 right before 9 pm, 5 in 10 later.', src: 'From 40 answers', v: 'clash', act: ['Plan before 9 pm', 'Keep evenings'] },
  { said: 'Arrays: I’m weak at these', when: 'Onboarding', saw: 'Solved alone, 3 times, no hints.', src: 'From 3 checks', v: 'better' },
  { said: 'Recursion: I know this', when: 'Onboarding', saw: 'Proven in August, 2 of 4 since. Last proof 12 days ago.', src: 'From 4 checks', v: 'fading', act: ['Keep it · 10 min'] },
  { said: 'Graphs: I know this', when: 'Onboarding', saw: 'Not tested yet. You’ve skipped the last three Graphs sessions.', src: 'From your last 3 plans', v: 'none', act: ['Show me · 3 questions'] },
  { said: 'I like building the parts nobody sees but everyone uses', when: 'Your why', saw: 'Nothing to check. I use it to pick examples.', src: 'You said it', v: 'yours' },
]
function Mirror() {
  const [settled, setSettled] = useState<Record<number, string>>({})
  return (
    <div className="page">
      <In i={0} className="row between" style={{ alignItems: 'flex-end', marginBottom: 32 }}>
        <div className="col" style={{ ['--g' as string]: '8px' }}>
          <span className="k">You, two ways</span>
          <h1 className="d2">What you said, and what I saw</h1>
        </div>
        <div className="row" style={{ ['--g' as string]: '20px' }}>
          <span className="c num">2 match · 1 doesn’t · 1 not shown yet</span>
          <Voice />
        </div>
      </In>
      <In i={1} className="yu-mirror" style={{ paddingBottom: 10 }}>
        <span className="k">You said</span><span /><span className="k">I saw</span>
      </In>
      {MIRROR.map((m, i) => (
        <In key={m.said} i={2 + i} className="yu-mirror yu-mrow yu-row">
          <div className="col" style={{ ['--g' as string]: '4px' }}>
            <p className="h3" style={{ fontWeight: 560 }}>{m.said}</p>
            <div className="row c" style={{ ['--g' as string]: '4px' }}><span className="grow">{m.when}</span><span className="yu-acts"><button className="btn txt" style={{ height: 24 }}>Edit</button><button className="btn txt" style={{ height: 24 }}>Forget</button></span></div>
          </div>
          <span className="yu-verdict" data-k={settled[i] ? 'match' : m.v === 'better' || m.v === 'fading' || m.v === 'yours' ? undefined : m.v}>{settled[i] ? 'Settled' : VERDICT[m.v]}</span>
          <div className="col" style={{ ['--g' as string]: '4px' }}>
            <p className="s">{m.saw}</p>
            <div className="row c" style={{ ['--g' as string]: '6px' }}>
              <span className="grow">{settled[i] ?? m.src}</span>
              {m.act && !settled[i] && (
                <span className="row" style={{ ['--g' as string]: '4px' }}>
                  <button className="btn sec sm" onClick={() => setSettled((s) => ({ ...s, [i]: m.act![0] === 'Plan before 9 pm' ? 'Your plan now favours before 9 pm' : 'Added to Today' }))}>{m.act[0]}</button>
                  {m.act[1] && <button className="btn txt" onClick={() => setSettled((s) => ({ ...s, [i]: 'Kept yours. I’ll stop suggesting it.' }))}>{m.act[1]}</button>}
                </span>
              )}
            </div>
          </div>
        </In>
      ))}
      <Pin n={1} float style={{ right: 40, top: 60 }}>PRN-01 as the layout: every claim sits beside its evidence. The gutter says where they disagree, and one tap settles it.</Pin>
    </div>
  )
}

/* ── 5 · Semester: the model as a history, each belief pinned to the day it was learned ──────── */
const TERM_WEEKS = 18
const TERM = Array.from({ length: TERM_WEEKS * 7 }, (_, i) => {
  const r = Math.sin(i * 12.9898) * 43758.5453
  const f = r - Math.floor(r)
  const ramp = i / (TERM_WEEKS * 7)
  return f < 0.42 - ramp * 0.15 ? 0 : f < 0.7 ? 1 : f < 0.9 ? 2 : 3
})
const PINS = [
  { d: 3, k: 'Why', v: KNOW[1]!.v, src: 'You said in onboarding' },
  { d: 38, k: 'Proven', v: 'Recursion, first time', src: 'Right first try on the Board' },
  { d: 71, k: 'Goal', v: KNOW[0]!.v, src: 'You said, 3 Nov' },
  { d: 92, k: 'Best time', v: KNOW[2]!.v, src: 'From 14 sessions' },
  { d: 109, k: 'Watch out for', v: KNOW[3]!.v, src: 'From 6 checks' },
  { d: 119, k: 'Noticed', v: NOTICED[0]!.v, src: NOTICED[0]!.src },
]
const termDate = (i: number) => {
  const d = new Date(2026, 6, 28)
  d.setDate(d.getDate() + i)
  return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
}
function Semester() {
  const [sel, setSel] = useState(109)
  const cell = 44
  const shade = ['var(--w-2)', 'var(--w-4)', '#7a7a7a', 'var(--w-text)']
  const pin = PINS.find((p) => p.d === sel)
  const n = TERM[sel]!
  return (
    <div className="page">
      <In i={0} className="row between" style={{ alignItems: 'flex-end' }}>
        <div className="col" style={{ ['--g' as string]: '8px' }}>
          <span className="k">Semester 5 · 28 Jul to today</span>
          <h1 className="d2">Everything I know about you, and when I learned it</h1>
        </div>
      </In>
      <In i={1} style={{ marginTop: 40, position: 'relative' }}>
        <div className="row" style={{ ['--g' as string]: '0px', marginBottom: 8 }}>
          {['Aug', 'Sep', 'Oct', 'Nov'].map((m, i) => <span key={m} className="c" style={{ width: i === 3 ? 'auto' : cell * 4.4 + 18 }}>{m}</span>)}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: `repeat(${TERM_WEEKS}, ${cell}px)`, gridTemplateRows: 'repeat(7, 18px)', gridAutoFlow: 'column', gap: 6, columnGap: 18 }} role="listbox" aria-label="Proof by day, this semester">
          {TERM.map((h, i) => {
            const p = PINS.find((x) => x.d === i)
            return (
              <button key={i} role="option" aria-selected={i === sel} aria-label={`${termDate(i)}: ${h} proofs${p ? `, learned: ${p.k}` : ''}`} className="yu-cell" data-sel={i === sel ? '' : undefined}
                onMouseEnter={() => setSel(i)} onFocus={() => setSel(i)}
                style={{ width: cell, height: 18, borderRadius: 5, background: shade[h], position: 'relative' }}>
                {p && <i style={{ position: 'absolute', left: '50%', top: '50%', width: 8, height: 8, margin: '-4px 0 0 -4px', borderRadius: 2, transform: 'rotate(45deg)', background: 'var(--w-bg)', boxShadow: '0 0 0 1.5px var(--w-text)' }} />}
              </button>
            )
          })}
        </div>
        <div className="row c" style={{ ['--g' as string]: '16px', marginTop: 12 }}>
          <span className="row" style={{ ['--g' as string]: '6px' }}><i style={{ width: 8, height: 8, transform: 'rotate(45deg)', boxShadow: '0 0 0 1.5px var(--w-text)', display: 'inline-block' }} />Something I learned about you</span>
          <span>Darker means more proof that day</span>
        </div>
      </In>
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 360px', gap: 56, marginTop: 40, alignItems: 'start' }}>
        <In i={2} className="card" style={{ minHeight: 210 }}>
          <div key={sel} className="yu-swap col" style={{ ['--g' as string]: '12px' }}>
            <div className="row" style={{ ['--g' as string]: '10px' }}><span className="h2">{termDate(sel)}</span><span className="c num">{n === 0 ? 'No proof' : `${n} proof${n > 1 ? 's' : ''}`}</span></div>
            {pin && (
              <div className="card up tight col" style={{ ['--g' as string]: '4px' }}>
                <span className="k">Learned · {pin.k}</span><span className="s">{pin.v}</span><span className="c">{pin.src}</span>
                <div className="row" style={{ ['--g' as string]: '2px' }}><button className="btn txt" style={{ paddingLeft: 0 }}>Edit</button><button className="btn txt">Forget</button></div>
              </div>
            )}
            {n > 0 && <div className="row wrap" style={{ ['--g' as string]: '16px' }}>{proofsOn(sel, n).map((p, j) => <div key={j} className="row" style={{ ['--g' as string]: '8px' }}><span className="tag">{p.t}</span><span className="c">{p.how}</span></div>)}</div>}
            {!pin && n === 0 && <p className="c">Nothing happened this day, and nothing faded because of it.</p>}
          </div>
        </In>
        <In i={3} as="section" className="col" style={{ ['--g' as string]: '0px' }}>
          <span className="k" style={{ marginBottom: 6 }}>Learned this term</span>
          {PINS.map((p) => (
            <button key={p.d} className="row hair" onMouseEnter={() => setSel(p.d)} onFocus={() => setSel(p.d)} style={{ ['--g' as string]: '12px', padding: '10px 0', textAlign: 'start', opacity: sel === p.d ? 1 : 0.72, transition: 'opacity 150ms' }}>
              <span className="c num" style={{ width: 84 }}>{termDate(p.d).replace(/^\w+ /, '')}</span>
              <span className="s grow" style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{p.k}: {p.v}</span>
            </button>
          ))}
          <div className="col" style={{ ['--g' as string]: '8px', marginTop: 20 }}>
            {BRANCHES.map((b) => <div key={b.b} className="row" style={{ ['--g' as string]: '10px' }}><span className="c" style={{ width: 112 }}>{b.b}</span><span className="grow"><Bar v={b.v} /></span><span className="c num">{b.of}</span></div>)}
          </div>
        </In>
      </div>
      <In i={4} className="hair" style={{ marginTop: 32, paddingTop: 20 }}><Voice sample /></In>
      <Pin n={1} float style={{ right: 40, top: 60 }}>Evidence one tap away, literally: every belief is a diamond on the day it was learned. Scrub the term to replay how Plux came to know you.</Pin>
    </div>
  )
}

export const you: Screen = {
  id: 'you',
  label: 'You',
  tab: 'You',
  variants: [
    { name: 'Ledger', axis: 'Evidence pushed: scrub a day, filter a branch, contest a card in place', render: () => <Ledger /> },
    { name: 'Still true', axis: 'Evidence + the model as a stack you keep, correct or forget', render: () => <StillTrue /> },
    { name: 'Specimen', axis: 'you as one card, labelled like a diagram', render: () => <Specimen /> },
    { name: 'Mirror', axis: 'what you said beside what Plux saw, verdict in the gutter', render: () => <Mirror /> },
    { name: 'Semester', axis: 'the model as history: beliefs pinned to the day they were learned', render: () => <Semester /> },
  ],
}

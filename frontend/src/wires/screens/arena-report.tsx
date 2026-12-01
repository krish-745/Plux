/*
 * Arena report: after the technical round. Mistakes first, explanation after, every grade read three times
 * (a split doesn't count), and the plan change it causes with Undo. Four ways to hand that back:
 *   Replay     your own words on a tape       Scorecard  a post-match stat sheet
 *   Redline    the transcript, marked up      Next rep   only the weakest moment, tried again
 */
import { useState } from 'react'
import { In, Pin, Plux, Tile, type Screen } from '../kit'
import './arena.css'

const CRITERIA = [
  { name: 'Problem solving', g: [3, 3, 4], quote: 'Then a token bucket per key in Redis, refilled every second.', why: 'Picked a real design and placed it.', at: 0.3 },
  { name: 'Trade-offs', g: [2, 2, 2], quote: 'Sliding window is more exact, I think.', why: 'Named the option, not what it costs.', at: 0.55, better: 'A sliding window is exact but stores a timestamp per request. The bucket is one counter per key, so it’s cheaper, and it lets short bursts through, which suits an API.' },
  { name: 'Clarity', g: [3, 3, 3], quote: 'First, is the limit per user or per API key?', why: 'Asked before designing.', at: 0.12 },
  { name: 'Edge cases', g: [1, 3, 4], quote: 'We could just let requests through?', why: 'The three gradings disagree, so this one isn’t counted.', at: 0.8, split: true },
]
const agreed = (g: number[]) => Math.round(g.reduce((a, b) => a + b, 0) / g.length)

function PlanChange() {
  const [undone, setUndone] = useState(false)
  return (
    <div className="card tight row" style={{ ['--g' as string]: '16px', background: 'var(--w-2)' }}>
      <Plux size={32} />
      <div className="col grow" style={{ ['--g' as string]: '2px' }}>
        <span className="k">{undone ? 'You undid it' : 'Done by Plux'}</span>
        <span className="s">{undone ? 'Your plan is as it was.' : 'Added “Trade-offs, out loud” to Thursday, 10 min'}</span>
      </div>
      <button className="btn txt" onClick={() => setUndone((x) => !x)}>{undone ? 'Redo' : 'Undo'}</button>
    </div>
  )
}

const Grades = ({ g, split }: { g: number[]; split?: boolean }) => (
  <span className={`ar-g${split ? ' split' : ''}`} aria-label={`Graded ${g.join(', ')}`}>{g.map((x, i) => <b key={i}>{x}</b>)}</span>
)

/* 1 ─ Replay: the 15 minutes as a tape. Weak moments are marked first; tap one and hear your own words back. */
function Replay() {
  const order = [1, 3, 0, 2]
  const [sel, setSel] = useState(1)
  const c = CRITERIA[sel]!
  const bars = Array.from({ length: 120 }, (_, i) => ({ h: 20 + ((i * 37) % 60), you: Math.floor(i / 12) % 2 === 1 }))
  return (
    <div className="page">
      <In i={0} className="row between" style={{ alignItems: 'flex-end' }}>
        <div className="col" style={{ ['--g' as string]: '6px' }}>
          <span className="k">Technical round · rate limiter · 14:52</span>
          <h1 className="d2">Hear the two moments to fix</h1>
        </div>
        <span className="c">Graded three times. Solid on 2 of 3 counted.</span>
      </In>
      <In i={1} className="ar-tape" style={{ marginTop: 32 }}>
        {bars.map((b, i) => <i key={i} data-you={b.you ? '' : undefined} style={{ height: `${b.h}%` }} />)}
        <span className="ar-head" style={{ left: `${c.at * 100}%` }} />
        {CRITERIA.map((x, i) => (
          <button key={x.name} className="ar-mark" data-on={i === sel ? '' : undefined} style={{ left: `${x.at * 100}%` }} onClick={() => setSel(i)} aria-label={x.name}>
            <b>{order.indexOf(i) + 1}</b><span />
          </button>
        ))}
      </In>
      <div className="row" style={{ ['--g' as string]: '8px', marginTop: 12 }}>
        <span className="c">Light bars are you, dark bars are the interviewer. Numbers are the order to replay them in.</span>
      </div>
      <div key={sel} style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: 40, marginTop: 36 }}>
        <div className="col ar-swap" style={{ ['--g' as string]: '16px' }}>
          <span className="row" style={{ ['--g' as string]: '12px' }}><span className="k">{c.name}</span><Grades g={c.g} split={c.split} /></span>
          <p className="d2" style={{ fontSize: 34 }}>“{c.quote}”</p>
          <div className="row"><button className="btn pri">▶ Play it · 0:12</button><span className="c">{c.why}</span></div>
          {c.better && <div className="card sunk" style={{ marginTop: 8 }}><span className="k">A stronger answer</span><p className="b" style={{ marginTop: 8 }}>{c.better}</p></div>}
        </div>
        <div className="col" style={{ ['--g' as string]: '12px' }}>
          <span className="k">What it changes</span>
          <PlanChange />
          <div className="row" style={{ ['--g' as string]: '12px', marginTop: 8 }}><Tile t="Trade-offs" s="shaky" n={2} w={120} /><p className="c">Your Trade-offs card stays at 2. One more round like this and it moves.</p></div>
        </div>
      </div>
      <Pin n={1} float style={{ right: 40, top: 60 }}>Your own voice is the most honest feedback. Mistakes are numbered first on the tape, the good moments after.</Pin>
    </div>
  )
}

/* 2 ─ Scorecard: a post-match stat sheet. Three grades per row, their agreement, and the split row set aside. */
function Scorecard() {
  return (
    <div className="page">
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 360px', gap: 56, alignItems: 'end' }}>
        <In i={0} className="col" style={{ ['--g' as string]: '6px' }}>
          <span className="k">Full time · technical round · 14:52</span>
          <h1 className="d1">Solid on 2 of 3</h1>
          <p className="b soft">One row split between the graders, so it isn’t counted. Last time: solid on 3 of 4.</p>
        </In>
        <In i={1} className="row" style={{ ['--g' as string]: '28px' }}>
          {[['Turns', '5'], ['Your talk', '58%'], ['Longest pause', '9 s']].map(([k, v]) => <div key={k} className="col" style={{ ['--g' as string]: '2px' }}><span className="h1 num">{v}</span><span className="c">{k}</span></div>)}
        </In>
      </div>
      <In i={2} style={{ marginTop: 48 }}>
        <div className="ar-score" style={{ paddingTop: 0, borderTop: 0 }}><span className="k">Criterion</span><span className="k">Graders</span><span className="k">Your words</span><span className="k" style={{ textAlign: 'end' }}>Counts as</span></div>
        {[...CRITERIA].sort((a, b) => agreed(a.g) - agreed(b.g)).map((c, i) => (
          <In key={c.name} i={i + 3} className="ar-score" style={{ opacity: c.split ? 0.6 : 1 }}>
            <span className="h3">{c.name}</span>
            <Grades g={c.g} split={c.split} />
            <span className="col" style={{ ['--g' as string]: '2px' }}><span className="s">“{c.quote}”</span><span className="c">{c.why}</span></span>
            <span className="h3 num" style={{ textAlign: 'end' }}>{c.split ? 'Not counted' : `${agreed(c.g)} of 4`}</span>
          </In>
        ))}
      </In>
      <In i={8} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24, marginTop: 40 }}>
        <PlanChange />
        <div className="row" style={{ justifyContent: 'flex-end' }}><button className="btn sec">Rematch</button><button className="btn pri">Practise trade-offs · 10 min</button></div>
      </In>
      <Pin n={1} float style={{ right: 40, top: 60 }}>Rows sort weakest first. Showing all three grades makes the agreement rule visible instead of a footnote.</Pin>
    </div>
  )
}

/* 3 ─ Redline: the transcript as a marked-up page. Weak phrases struck, better ones written in, grades in the margin. */
function Redline() {
  const [shown, setShown] = useState<number | null>(1)
  const turns = [
    { them: 'Design a rate limiter for our public API. Where do you start?', you: <>First, is the limit per user or per API key? And what happens to a request over the limit?</>, note: { c: 'Clarity', g: [3, 3, 3], t: 'Asked before designing. Keep this.' } },
    { them: 'Why a bucket and not a sliding window?', you: <><span className="ar-strike">Sliding window is more exact, I think.</span> <span className="ar-ins">A window stores a timestamp per request; a bucket is one counter per key.</span> The bucket is cheaper and allows bursts.</>, note: { c: 'Trade-offs', g: [2, 2, 2], t: 'You named the option, not its cost. Say what each one stores.' } },
    { them: 'Redis goes down for a minute. What happens?', you: <><span className="ar-strike">Hmm. We could just let requests through?</span> Or keep a small local count on each server.</>, note: { c: 'Edge cases', g: [1, 3, 4], t: 'Graders split, so not counted. Lead with the local count, then say what it costs.' } },
  ]
  return (
    <div className="page" style={{ maxWidth: 1120 }}>
      <In i={0} className="col" style={{ ['--g' as string]: '6px', marginBottom: 32 }}>
        <span className="k">Technical round · marked by three graders</span>
        <h1 className="d2">Your answers, marked up</h1>
      </In>
      <div className="col" style={{ ['--g' as string]: '0px' }}>
        {turns.map((t, i) => (
          <In key={i} i={i + 1} className="ar-doc ar-say">
            <div className="col" style={{ ['--g' as string]: '10px' }}>
              <p className="s soft">Interviewer: {t.them}</p>
              <p className="h2" style={{ lineHeight: 1.45, fontWeight: 520 }}>{t.you}</p>
            </div>
            <button className="col" onClick={() => setShown(shown === i ? null : i)} style={{ ['--g' as string]: '8px', textAlign: 'start', paddingLeft: 16 }}>
              <span className="row" style={{ ['--g' as string]: '10px' }}><span className="k">{t.note.c}</span><Grades g={t.note.g} split={t.note.c === 'Edge cases'} /></span>
              <div className="ar-reveal" data-on={shown === i ? '' : undefined}><div><p className="s">{t.note.t}</p></div></div>
              {shown !== i && <span className="c">Show the note</span>}
            </button>
          </In>
        ))}
      </div>
      <In i={5} className="row" style={{ marginTop: 32, ['--g' as string]: '16px' }}>
        <div className="grow"><PlanChange /></div>
        <button className="btn pri">Say the marked lines again</button>
      </In>
      <Pin n={1} float style={{ right: 40, top: 60 }}>A teacher’s markup, which every student recognises. Rewrites go inline so the fix sits beside the slip.</Pin>
    </div>
  )
}

/* 4 ─ Next rep: the report is the next attempt. One weak moment, you try it again first, then see a stronger answer. */
function NextRep() {
  const [hold, setHold] = useState(false)
  const [tried, setTried] = useState(false)
  return (
    <div className="page" style={{ maxWidth: 900, minHeight: '100dvh', display: 'flex', flexDirection: 'column', justifyContent: 'center', paddingBottom: 160 }}>
      <In i={0} className="row" style={{ ['--g' as string]: '12px' }}><Plux size={36} /><span className="s soft">Good round. One moment is worth doing again.</span></In>
      <In i={1}><span className="k" style={{ display: 'block', marginTop: 32 }}>Trade-offs · graded 2, 2, 2</span></In>
      <In i={2}><h1 className="d2" style={{ marginTop: 10 }}>“Why a bucket and not a sliding window?”</h1></In>
      <In i={3}><p className="b soft" style={{ marginTop: 14 }}>You said: “Sliding window is more exact, I think.” Say it again, and this time name what each one costs.</p></In>
      <In i={4} className="row" style={{ marginTop: 28, ['--g' as string]: '16px' }}>
        <button className="ar-talk" style={{ width: 72, height: 72 }} data-on={hold ? '' : undefined} onPointerDown={() => setHold(true)} onPointerUp={() => { setHold(false); setTried(true) }} onPointerLeave={() => hold && (setHold(false), setTried(true))} aria-label="Hold to answer">
          {hold ? <span className="ar-bars">{Array.from({ length: 5 }, (_, i) => <i key={i} />)}</span> : 'Hold'}
        </button>
        <span className="s soft">{tried ? 'Got it. Here’s a stronger version to compare.' : 'Hold to answer · or'} {!tried && <button className="btn txt" onClick={() => setTried(true)}>just show me</button>}</span>
      </In>
      <div className="ar-reveal" data-on={tried ? '' : undefined} style={{ marginTop: 20 }}>
        <div>
          <div className="card up" style={{ padding: 24 }}>
            <span className="k">A stronger answer</span>
            <p className="b" style={{ marginTop: 8 }}>{CRITERIA[1]!.better}</p>
          </div>
        </div>
      </div>
      <In i={5} style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: 24, alignItems: 'center', marginTop: 40 }}>
        <Tile t="Trade-offs" s="shaky" n={2} w={104} />
        <div className="col" style={{ ['--g' as string]: '10px' }}>
          <PlanChange />
          <span className="row" style={{ ['--g' as string]: '16px' }}><button className="btn txt" style={{ paddingLeft: 0 }}>See the full report</button><span className="c">Problem solving 3 · Clarity 3 · Edge cases split</span></span>
        </div>
      </In>
      <Pin n={1} float style={{ right: 40, top: 80 }}>Think before reveal: the stronger answer waits until you’ve tried again. Everything else folds into one quiet line.</Pin>
    </div>
  )
}

export const arenaReport: Screen = {
  id: 'arena-report',
  label: 'Arena report',
  tab: 'Arena',
  variants: [
    { name: 'Replay', axis: 'your own words on a tape, weak moments numbered first', render: () => <Replay /> },
    { name: 'Scorecard', axis: 'a post-match stat sheet, all three grades shown', render: () => <Scorecard /> },
    { name: 'Redline', axis: 'the transcript as a marked-up page', render: () => <Redline /> },
    { name: 'Next rep', axis: 'the report is the next attempt: try again, then compare', render: () => <NextRep /> },
  ],
}

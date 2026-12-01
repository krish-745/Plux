/*
 * Admin and eval lab, round 3 (PRD v2 `04` §4.8, `06`, `07` §7.2; T059). Plain by spec: function over form.
 * Both variants run on ONE live snapshot of one sample student that the admin edits (scores, hours, goal), and every
 * panel reads it: the six presets, Adobe's eight cases with pass / fail / blocked, the weak-beside-strong split, the
 * clock that moves deck, packs, reviews and plan, the bank by route, the proof rule and its shadow, levers, eval lab.
 *   Console  one section at a time, the snapshot pinned on top: the admin's day-to-day tool
 *   Bench    snapshot left, the case runner centre, clock and what was sent right: a judge runs a case in a minute
 * Rules are /mvp's (adminLab.ts, evalLab.ts). Fixtures and sample numbers say so where they appear.
 */
import { useState, type ReactNode } from 'react'
import { type Screen } from '../kit'
import { useAdmin, type Admin } from './admin-model'
import { Bank, Cases, Clock, Evals, Fx, Levers, Presets, Proof, Sent, Snapshot, Split } from './admin-parts'
import './admin.css'

function Head({ a, children }: { a: Admin; children?: ReactNode }) {
  const [sure, setSure] = useState(false)
  return (
    <header className="ad-head row between">
      <div className="row">
        <h1 className="h2">Funda admin</h1>
        <Fx t="Sample data" />
        {children}
      </div>
      {sure ? (
        <div className="row" style={{ ['--g' as string]: '6px' }}>
          <span className="c">Edits, clock, sent cards and the queue go back to the seed.</span>
          <button className="btn pri sm" onClick={() => (a.reset(), setSure(false))}>Yes, reset</button>
          <button className="btn txt sm" onClick={() => setSure(false)}>Cancel</button>
        </div>
      ) : (
        <button className="btn sec sm" onClick={() => setSure(true)}>Reset to seed</button>
      )}
    </header>
  )
}

const SECTIONS = [
  { id: 'cases', t: 'Eight cases' },
  { id: 'split', t: 'Weak beside strong' },
  { id: 'presets', t: 'Judge presets' },
  { id: 'clock', t: 'Clock' },
  { id: 'sent', t: 'Sent to student' },
  { id: 'levers', t: 'Lever suite' },
  { id: 'proof', t: 'Proof rule' },
  { id: 'bank', t: 'Bank coverage' },
  { id: 'evals', t: 'Eval lab' }
] as const
type SecId = (typeof SECTIONS)[number]['id']

function Console() {
  const a = useAdmin()
  const [sec, setSec] = useState<SecId>('cases')
  const [open, setOpen] = useState(true)
  const live = a.s.sent.filter((c) => !c.undone).length
  return (
    <div className="ad ad-console">
      <Head a={a} />
      <div className="ad-body">
        <nav className="ad-nav" aria-label="Admin sections">
          {SECTIONS.map((x) => (
            <button key={x.id} aria-current={sec === x.id ? 'page' : undefined} onClick={() => setSec(x.id)}>
              <span className="grow">{x.t}</span>
              {x.id === 'sent' && live > 0 && <span className="num c">{live}</span>}
              {x.id === 'clock' && a.s.day > 0 && <span className="num c">+{a.s.day}</span>}
            </button>
          ))}
        </nav>
        <main className="ad-main">
          <section className="ad-sec ad-pinned">
            <header className="row between">
              <h2 className="h2">Snapshot</h2>
              <button className="btn txt sm" onClick={() => setOpen((o) => !o)}>{open ? 'Hide inputs' : 'Edit inputs'}</button>
            </header>
            {open ? <Snapshot a={a} /> : <p className="c num">{a.s.hours} h a week · {Object.keys(a.s.scores).length} score edits · day +{a.s.day}</p>}
          </section>
          {sec === 'cases' && <Cases a={a} />}
          {sec === 'split' && <Split a={a} />}
          {sec === 'presets' && <Presets a={a} />}
          {sec === 'clock' && <Clock a={a} />}
          {sec === 'sent' && <Sent a={a} />}
          {sec === 'levers' && <Levers a={a} />}
          {sec === 'proof' && <Proof a={a} />}
          {sec === 'bank' && <Bank a={a} />}
          {sec === 'evals' && <Evals a={a} />}
        </main>
      </div>
    </div>
  )
}

const BELOW = [
  { id: 'presets', t: 'Six presets' },
  { id: 'levers', t: 'Levers' },
  { id: 'proof', t: 'Proof rule' },
  { id: 'bank', t: 'Bank by route' },
  { id: 'evals', t: 'Eval lab' }
] as const
function Bench() {
  const a = useAdmin()
  const [n, setN] = useState(5)
  const [split, setSplit] = useState(false)
  const [below, setBelow] = useState<(typeof BELOW)[number]['id']>('presets')
  return (
    <div className="ad ad-bench">
      <Head a={a}>
        <span className="c">Edit the student, run a case, send the card, move the clock.</span>
      </Head>
      <div className="ad-cols">
        <aside className="ad-col-l">
          <section className="ad-sec">
            <h2 className="h2">The student</h2>
            <Snapshot a={a} dense />
          </section>
        </aside>
        <main className="ad-col-c">
          <div className="ad-seg" role="tablist">
            <button role="tab" aria-selected={!split} onClick={() => setSplit(false)}>One case</button>
            <button role="tab" aria-selected={split} onClick={() => setSplit(true)}>Weak beside strong</button>
          </div>
          {split ? <Split a={a} /> : <Cases a={a} pick={n} onPick={setN} />}
        </main>
        <aside className="ad-col-r">
          <Clock a={a} slim />
          <Sent a={a} />
        </aside>
      </div>
      <div className="ad-below">
        <div className="ad-seg" role="tablist">
          {BELOW.map((b) => (
            <button key={b.id} role="tab" aria-selected={below === b.id} onClick={() => setBelow(b.id)}>{b.t}</button>
          ))}
        </div>
        {below === 'presets' && <Presets a={a} />}
        {below === 'levers' && <Levers a={a} />}
        {below === 'proof' && <Proof a={a} />}
        {below === 'bank' && <Bank a={a} />}
        {below === 'evals' && <Evals a={a} />}
      </div>
    </div>
  )
}

export const admin: Screen = {
  id: 'admin',
  label: 'Admin',
  tab: 'You',
  variants: [
    { name: 'Console', axis: 'one section at a time, the editable snapshot pinned on top', bare: true, render: () => <Console /> },
    { name: 'Bench', axis: 'a judge runs a case in a minute: student left, case centre, clock right', bare: true, render: () => <Bench /> }
  ]
}

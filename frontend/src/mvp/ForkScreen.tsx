/**
 * The Fork (FORK-01…09): at a checkpoint the student sees each journey side by side, what the evidence says, and
 * chooses. Funda recommends one path and never chooses for them. Whatever they pick becomes a change card (FORK-08).
 * Riya's two journeys here are the prototype's two sample journeys. The numbers are sample data.
 */
import { Radio, RadioGroup } from '@ui-sdk/react/radio'
import { useEffect, useState } from 'react'
import { GlassBadge, sweepInto } from '@/base/glass'
import Dim from '@/base/Dim'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { NAMES, PERSONAS, journey, type PersonaId } from '@/base/journey'
import { reveal } from '@/base/reveal'
import { useTrack } from '@/base/store'
import { feel, rest } from '@/base/theme'
import { add, dayLabel, forecast, log } from './log'
import { readinessOf } from './readiness'
import { SEM_END } from './calendar'

function shared() {
  const a = new Set(PERSONAS.sde.branches.flatMap((b) => b.skills.map((s) => s.t)))
  return PERSONAS.pm.branches.flatMap((b) => b.skills).filter((s) => a.has(s.t)).length
}

const JOURNEYS = [
  { id: 'sde' as const, t: 'Backend engineer', art: 'code', trend: '+11 this semester', pull: '30% of free hours', taps: 'Tapped “fine” after the trial', pace: '1 card every 2 hours', cost: '6 hours a week' },
  { id: 'pm' as const, t: 'Product founder', art: 'lamp', trend: '+4 this semester', pull: '70% of free hours', taps: 'Tapped “more of this” after the trial', pace: '1 card every 4 hours', cost: '7 hours a week' }
]
const CHOICES = [
  { id: 'commit', t: 'Commit to one', s: 'All your hours go to one journey. The other is stashed with its cards kept.' },
  { id: 'lead', t: 'Lead with one, keep one on the side', s: 'The side journey gets about a fifth of your free hours.', pick: true },
  { id: 'explore', t: 'Keep exploring', s: 'Both stay open until the next checkpoint, at the end of Sem 6.' },
  { id: 'stash', t: 'Stash one', s: 'Put one away for now. Its evidence is kept and it can come back.' }
]
/** The same forecast Plan's header shows (PLAN-05), so a journey never has two different numbers. Committing adds about 8 points. */
const range = (ready: number, extra = 0) => {
  const f = forecast(ready)
  return { lo: Math.min(100, f.lo + extra), hi: Math.min(100, f.hi + extra) }
}
const pct = (r: { lo: number; hi: number }) => `${r.lo}–${r.hi}%`

export default function ForkScreen() {
  useTrack(journey, log)
  const [lead, setLead] = useState<PersonaId>('sde')
  const [done, setDone] = useState('')
  useEffect(() => {
    rest('asking')
    return () => rest(null)
  }, [])
  const rows = JOURNEYS.map((j) => ({ ...j, ready: readinessOf(j.id) }))
  const other = rows.find((r) => r.id !== lead)!
  const first = rows.find((r) => r.id === lead)!
  const common = shared()
  const [sde, pm] = rows as [(typeof rows)[0], (typeof rows)[0]]
  const PATHS = [
    { id: 'close', t: 'Close the gap in product', s: 'Keep both, with product cards first for six weeks.', f: `${NAMES.pm} ${pct(range(pm.ready, 8))} by ${PERSONAS.pm.by}` },
    { id: 'shift', t: 'Shift to product engineering', s: 'A neighbouring goal that keeps every backend card you’ve proven.', f: `About ${pct(range(sde.ready, 8))} by ${PERSONAS.sde.by}`, pick: true },
    { id: 'split', t: 'Keep both with a split', s: '60:40 towards backend, by your free hours.', f: `${NAMES.sde} ${pct(range(sde.ready))}, ${NAMES.pm} ${pct(range(pm.ready, -6))}` }
  ]

  function choose(id: string, e: React.MouseEvent) {
    const what = CHOICES.find((c) => c.id === id)!
    const effect =
      id === 'commit' ? `${first.t} gets all your hours. ${other.t} is stashed, with its cards kept.`
      : id === 'lead' ? `${first.t} leads. ${other.t} keeps about a fifth of your free hours.`
      : id === 'stash' ? `${other.t} is stashed. Its ${other.ready}% is kept for when it comes back.`
      : 'Both stay open. I’ll ask again at the end of Sem 6.'
    add({ tier: 3, title: `${what.t}: ${id === 'explore' ? 'both journeys' : first.t}`, why: effect, source: 'Your choice at the Sem 5 checkpoint', state: 'applied', href: '#map' })
    if (id !== 'explore')
      add({ tier: 2, title: 'Sem 6 electives to match', why: lead === 'sde' ? 'CS340 Databases and CS330 Networks, in place of MG305.' : 'MG305 Product Management and DS210 Design Thinking, in place of CS330.', source: 'Follows your checkpoint choice', state: 'proposed' })
    setDone(effect)
    feel('replan', e.currentTarget)
  }

  return (
    <main className="scene mv-fork" data-req="FORK">
      <header ref={reveal} className="plan-head t-stagger">
        <div>
          <p className="h-goal t-stagger-line t-stagger-line--1">Checkpoint · end of Sem 5 · {dayLabel(SEM_END)}</p>
          <h1 className="t-stagger-line t-stagger-line--2">Two journeys. Time to choose how they share your week.</h1>
        </div>
      </header>

      <div className="mv-fork-grid">
        <table className="mv-table" aria-label="Your journeys side by side">
          <thead>
            <tr>
              <th />
              {rows.map((r) => (
                <th key={r.id} scope="col">
                  <span className="mv-j">
                    <Dim name={r.art} size={34} /> {r.t}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr data-req="FORK-01">
              <th scope="row">Proof<small>Readiness now</small></th>
              {rows.map((r) => (
                <td key={r.id}>
                  <b>{r.ready}%</b> <small>{r.trend}</small>
                </td>
              ))}
            </tr>
            <tr data-req="FORK-02">
              <th scope="row">Pull<small>Where your free time went, 4 weeks</small></th>
              {rows.map((r) => (
                <td key={r.id}>
                  <b>{r.pull}</b> <small>{r.taps}</small>
                </td>
              ))}
            </tr>
            <tr data-req="FORK-03">
              <th scope="row">Pace<small>Cards proven per hour</small></th>
              {rows.map((r) => (
                <td key={r.id}>
                  <b>{r.pace}</b>
                </td>
              ))}
            </tr>
            <tr data-req="FORK-04">
              <th scope="row">Forecast<small>By the goal date, likely range</small></th>
              {rows.map((r) => (
                <td key={r.id}>
                  <b>{pct(range(r.ready))}</b> <small>{pct(range(r.ready, 8))} if you commit</small>
                </td>
              ))}
            </tr>
            <tr data-req="FORK-05">
              <th scope="row">Cost<small>To keep it alive</small></th>
              {rows.map((r) => (
                <td key={r.id}>
                  <b>{r.cost}</b>
                </td>
              ))}
            </tr>
            <tr data-req="FORK-06">
              <th scope="row">Shared<small>Cards in common</small></th>
              <td colSpan={2}>
                <b>{common ? `${common} cards` : 'None'}</b> <small>{common ? 'Those count for both.' : 'Keeping both costs full price for each.'}</small>
              </td>
            </tr>
          </tbody>
        </table>

        <aside className="mv-fork-say" data-req="FORK-09">
          <p className="mv-hand">You spend most of your free hours on product, and you prove backend cards twice as fast.</p>
          <p className="muted">Three ways to settle that. I’d pick the one marked, but it’s your call.</p>
          <ul className="mv-paths">
            {PATHS.map((p) => (
              <li key={p.id} className={cx({ 'is-pick': p.pick })}>
                <b>{p.t}</b>
                <small>{p.s}</small>
                <small className="mv-f">{p.f}</small>
                {p.pick && <GlassBadge className="mv-pick">I’d pick this</GlassBadge>}
              </li>
            ))}
          </ul>
        </aside>
      </div>

      <section className="mv-choose" data-req="FORK-07">
        <header>
          <h2>Your choice</h2>
          <RadioGroup className="mv-lead" aria-label="Which journey leads" value={lead} onValueChange={(v) => v && setLead(v)}>
            <span aria-hidden="true">Leading journey</span>
            {rows.map((r) => (
              <Radio key={r.id} value={r.id} className={cx('pill small', { picked: lead === r.id })}>
                {r.t}
              </Radio>
            ))}
          </RadioGroup>
        </header>
        {done ? (
          <div className="diff mv-done" role="status">
            <Dim name="sprout" size={34} />
            <div>
              <b>Done. It’s on Home as a change you can undo.</b>
              <small>{done} I’ve also proposed Sem 6 electives to match.</small>
            </div>
            {/* Picking your path is one of the few big moments, so Home arrives with the sweep, out of this button. */}
            <a
              className="pill small"
              href="#today"
              onClick={(e) => {
                e.preventDefault()
                sweepInto(() => (location.hash = 'today'), { from: e.currentTarget })
              }}
            >
              See it on Home
            </a>
          </div>
        ) : (
          <div className="mv-choices">
            {CHOICES.map((c) => (
              <button key={c.id} className="row-card mv-choice" onClick={(e) => choose(c.id, e)}>
                <span className="row-copy">
                  <b>{c.t}</b>
                  <small>{c.s}</small>
                </span>
                <Icon name="chev" size={18} className="row-go" />
              </button>
            ))}
          </div>
        )}
      </section>
    </main>
  )
}

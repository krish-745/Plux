/**
 * The practice desk (R-034, R-130), on Arena kit v2. Hints are free and the student sets the pace: no clock, the
 * question on the app's own pick rows, and the hint ladder as a deck of slips beside it (HintStack). One pick settles
 * a question: the right row turns pistachio, a wrong pick takes the amber edge, and the reason follows in a line.
 *
 * The cells in the bar keep the honest record as it goes: alone (paper), with a hint (half), shown (a ring, not counted),
 * not right (amber). The end says how many went alone, adds them to the solo rate (R-127), and points at the mock.
 */
import { useEffect, useRef, useState } from 'react'
import Icon from '@/base/Icon'
import { toast } from '@/base/glass'
import { useTrack } from '@/base/store'
import { AskRow, numberKey, rove } from '@/base/chat'
import { Cells, HintStack, MiniCard, type CellState, type Opponent } from '@/base/arena'
import { HINT_RUNGS, PRACTICE, arena, solo } from '@/mvp/arena'

type Try = { pick: number | null; rung: number; shown: boolean; ok: boolean }

const stateOf = (t?: Try): CellState => (!t ? 'blank' : t.shown ? 'shown' : !t.ok ? 'wrong' : t.rung ? 'hint' : 'done')
const noteOf = (t: Try) => (t.shown ? 'Shown, not counted' : !t.ok ? 'Not this one' : t.rung ? `With ${t.rung} hint${t.rung > 1 ? 's' : ''}` : 'Alone')

export default function PracticeRoom({ o, onLeave }: { o: Opponent; onLeave: () => void }) {
  useTrack(arena)
  const qs = PRACTICE
  const [at, setAt] = useState(0)
  const [rung, setRung] = useState(0)
  const [pick, setPick] = useState<number | null>(null)
  const [log, setLog] = useState<Try[]>([])
  const [done, setDone] = useState(false)
  const list = useRef<HTMLDivElement>(null)

  const q = qs[at]!
  const shown = rung >= HINT_RUNGS.length
  const answered = pick != null || shown
  const ok = pick === q.right && !shown
  const last = at === qs.length - 1
  const cells: CellState[] = qs.map((_, i) => (i === at && answered ? stateOf({ pick, rung, shown, ok }) : stateOf(log[i])))

  const next = () => {
    const t = { pick, rung, shown, ok }
    arena.tries.push({ ok, hints: rung })
    setLog((l) => [...l, t])
    if (last) return setDone(true)
    setAt(at + 1)
    setRung(0)
    setPick(null)
  }
  const hint = () => { if (!answered) setRung((r) => Math.min(HINT_RUNGS.length, r + 1)) }

  useEffect(() => { list.current?.querySelector<HTMLElement>('[data-row]')?.focus({ preventScroll: true }) }, [at])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (done || e.defaultPrevented || e.metaKey || e.ctrlKey || (e.target as HTMLElement).closest('input, textarea, [contenteditable]')) return
      if (e.key === 'h' || e.key === 'H') { e.preventDefault(); hint() }
      else if (e.key === 'Enter' && answered && !(e.target as HTMLElement).closest('button:not([data-row])')) { e.preventDefault(); next() }
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })

  if (done) return <End o={o} log={log} onLeave={onLeave} />

  const rungs = HINT_RUNGS.map((label, i) => ({
    label,
    body: i < 2 ? q.hints[i] : <><b>{q.options[q.right]}.</b> {q.why}</>,
  }))
  const said = shown ? 'Shown, not counted.' : ok ? (rung ? `Right, with ${rung} hint${rung > 1 ? 's' : ''}.` : 'Right, alone.') : 'Not this one.'

  return (
    <main className="ar1-room">
      <header className="ar1-bar">
        <button type="button" className="pill small ghosted" onClick={() => { onLeave(); toast(log.length ? `Kept ${log.length} tr${log.length > 1 ? 'ies' : 'y'} in your practice log` : 'Left the desk') }}>
          <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> Leave
        </button>
        <div className="ar1-bar-mid">
          <Cells cells={cells} at={at} />
        </div>
        <div className="ar1-bar-end">
          <span className="ui-status" data-state="idle">Practice · hints are free</span>
          <span className="ar1-bar-card" title={o.title}><MiniCard o={o} w={30} /></span>
        </div>
      </header>

      <div className="ar1-desk">
        <section className="ar1-q is-desk" key={q.id} aria-labelledby="ar1-qtext">
          <p className="ar1-q-meta">Question {at + 1} of {qs.length} · {q.source}</p>
          <h2 id="ar1-qtext">{q.q}</h2>
          <div
            ref={list}
            className="cht-rows ar1-opts"
            role="radiogroup"
            aria-labelledby="ar1-qtext"
            onKeyDown={(e) => { rove(e, list.current); if (!answered) numberKey(e, q.options.length, setPick); else if (/^[1-9]$/.test(e.key)) e.preventDefault() }}
          >
            {q.options.map((opt, i) => (
              <AskRow
                key={opt}
                opt={{ id: String(i), label: opt }}
                i={i}
                on={pick === i}
                mark={answered ? (i === q.right ? 'right' : pick === i ? 'wrong' : undefined) : undefined}
                onPress={() => !answered && setPick(i)}
              />
            ))}
          </div>
          {answered && (
            <div className="ar1-said" role="status">
              <p><b>{said}</b> {q.why}</p>
              <button type="button" className={last ? 'pill matte accent' : 'pill matte'} onClick={next}>
                {last ? 'Finish' : 'Next question'} <kbd className="ui-kbd">↵</kbd>
              </button>
            </div>
          )}
        </section>

        <aside className="ar1-stuck" aria-label="Hints">
          <h3>Stuck?</h3>
          <HintStack key={q.id} rungs={rungs} open={rung} onOpen={hint} locked={answered} />
          <p className="ar1-stuck-note">Hints cost nothing. A hinted answer still goes in your log, marked as hinted.</p>
        </aside>
      </div>
    </main>
  )
}

function End({ o, log, onLeave }: { o: Opponent; log: Try[]; onLeave: () => void }) {
  const qs = PRACTICE
  const alone = log.filter((t) => t.ok && !t.rung).length
  const s = solo()
  const weak = qs.find((_, i) => !(log[i]!.ok && !log[i]!.rung))
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end">
        <MiniCard o={o} w={64} />
        <h1>{alone} of {log.length} alone.{alone < log.length ? ' Hints cost nothing.' : ' No nudges needed.'}</h1>
        <ol className="ar1-tally">
          {qs.map((q, i) => (
            <li key={q.id}>
              <Cells cells={[stateOf(log[i])]} at={-1} label={q.skill} />
              <b>{q.skill}</b>
              <span>{noteOf(log[i]!)}</span>
            </li>
          ))}
        </ol>

        <div className="ar1-end-row">
          <div className="ar1-end-block">
            <h2>What it changed</h2>
            <p className="ar1-solo"><b>{s.alone} of {s.tried}</b> solved alone, across all your practice</p>
            <p>Practice never moves a level. It shows where you still need a nudge.</p>
          </div>
          <div className="ar1-end-block">
            <h2>Next</h2>
            <p className="ar1-next">{weak ? `${weak.skill} once more, then the timed mock.` : 'You’re ready for the timed mock.'}</p>
            <div className="ar1-end-acts">
              <button type="button" className="pill small" onClick={() => (location.hash = 'arena/mock')}>Sit the mock</button>
              {weak && <button type="button" className="pill small ghosted" onClick={() => toast(`${weak.source}, opened`)}><Icon name="book" size={14} /> Learn this</button>}
            </div>
          </div>
        </div>
        <div className="ar1-end-out"><button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button></div>
      </section>
    </main>
  )
}

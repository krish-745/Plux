/**
 * The sprint (M21: 80 in 8, a Studio game), on Arena kit v2. The slide started the clock, so the room opens on the
 * first item. One sum at a time, big, four answers on the app's own pick rows (keys 1 to 4), S to skip, no going back.
 * The whole set is one strip of ticks along the bottom (RunStrip), filling as the student goes.
 *
 * The ghost is the student's own best run, and it waits: never shown during, so it can't rush them. At the end it is
 * laid under this run and scans in tick by tick, then two checks code can mark (accuracy and reach), what it changed,
 * and one next step.
 */
import { useEffect, useMemo, useState } from 'react'
import Icon from '@/base/Icon'
import { toast } from '@/base/glass'
import { RollingNumber } from '@/base/motion/RollingNumber'
import { AskRow } from '@/base/chat'
import { Clock, MiniCard, RunStrip, TapeMove, Verdict, type Opponent, type Tick } from '@/base/arena'
import { GHOST, GHOST_SCORE, sprintItems } from './data'

const N = 80
/** a real minus, so a negative score never reads as a hyphen */
const num = (n: number) => (n < 0 ? `−${-n}` : String(n))

function useClock(total: number, on: boolean) {
  const [left, setLeft] = useState(total)
  useEffect(() => {
    if (!on) return
    const t0 = performance.now()
    const id = setInterval(() => setLeft(Math.max(0, total - (performance.now() - t0) / 1000)), 250)
    return () => clearInterval(id)
  }, [on, total])
  return left
}

export default function SprintRoom({ o, axis, onLeave }: { o: Opponent; axis: { k: string; you: number }; onLeave: () => void }) {
  const [run, setRun] = useState(0)
  return <Run key={run} o={o} axis={axis} onLeave={onLeave} again={() => setRun((r) => r + 1)} />
}

function Run({ o, axis, onLeave, again }: { o: Opponent; axis: { k: string; you: number }; onLeave: () => void; again: () => void }) {
  const items = useMemo(() => sprintItems(7, N), [])
  const total = o.mins * 60
  const [ticks, setTicks] = useState<Tick[]>(() => Array(N).fill('blank'))
  const [at, setAt] = useState(0)
  const [over, setOver] = useState(false)
  const left = useClock(total, !over)
  const score = ticks.reduce((s, t) => s + (t === 'right' ? 1 : t === 'wrong' ? -1 : 0), 0)

  useEffect(() => { if (!over && (left === 0 || at >= N)) setOver(true) }, [left, at, over])

  const answer = (i: number | null) => {
    if (over || at >= N) return
    const it = items[at]!
    setTicks((t) => t.map((x, j) => (j === at ? (i == null ? 'skip' : i === it.right ? 'right' : 'wrong') : x)))
    setAt((a) => a + 1)
  }
  /* capture, so the room's keys win over the bar's place keys */
  useEffect(() => {
    if (over) return
    const key = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || e.repeat) return
      const n = Number(e.key)
      if (Number.isInteger(n) && n >= 1 && n <= 4) { e.preventDefault(); answer(n - 1) }
      else if (e.key === 's' || e.key === 'S') { e.preventDefault(); answer(null) }
    }
    addEventListener('keydown', key, true)
    return () => removeEventListener('keydown', key, true)
  })

  if (over) return <End o={o} ticks={ticks} score={score} axis={axis} onLeave={onLeave} again={again} />

  const it = items[Math.min(at, N - 1)]!
  return (
    <main className="ar1-room">
      <header className="ar1-bar">
        <button type="button" className="pill small ghosted" onClick={() => { onLeave(); toast('Left the sprint. It didn’t count.') }}>
          <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> Leave
        </button>
        <div className="ar1-bar-mid">
          <Clock left={left} total={total} />
          <span className="ar1-score" aria-live="off">Score <b><RollingNumber value={num(score)} /></b></span>
        </div>
        <div className="ar1-bar-end">
          <span className="ui-status" data-state="idle">Counts toward proof</span>
          <span className="ar1-bar-card" title={o.title}><MiniCard o={o} w={30} /></span>
        </div>
      </header>

      <section className="ar1-sprint" aria-label={`Item ${at + 1} of ${N}`}>
        <p className="ar1-q-meta">{at + 1} of {N}</p>
        <p className="ar1-expr" key={at} aria-live="polite">{it.q}</p>
        <div className="cht-rows ar1-four" role="group" aria-label="Answers">
          {it.options.map((v, i) => (
            <AskRow key={`${at}-${i}`} opt={{ id: String(i), label: String(v) }} i={i} on={false} onPress={() => answer(i)} />
          ))}
        </div>
        <div className="ar1-sprint-foot">
          <button type="button" className="pill small ghosted" onClick={() => answer(null)}>Skip, 0 <kbd className="ui-kbd">S</kbd></button>
          <button type="button" className="pill small ghosted" onClick={() => setOver(true)}>End now</button>
        </div>
        <div className="ar1-sprint-strip"><RunStrip ticks={ticks} at={at} /></div>
      </section>
    </main>
  )
}

function End({ o, ticks, score, axis, onLeave, again }: { o: Opponent; ticks: Tick[]; score: number; axis: { k: string; you: number }; onLeave: () => void; again: () => void }) {
  const reached = ticks.filter((t) => t !== 'blank').length
  const answered = ticks.filter((t) => t === 'right' || t === 'wrong').length
  const right = ticks.filter((t) => t === 'right').length
  const acc = answered ? right / answered : 0
  const checks = [acc >= 0.9, reached >= N / 2]
  const d = score - GHOST_SCORE
  const vs = d > 0 ? `${d} past your best.` : d === 0 ? 'Level with your best.' : `${-d} short of your best.`
  const moved = checks.every(Boolean)
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end is-sprint">
        <MiniCard o={o} w={64} />
        <h1>Score {num(score)}, {reached} reached.</h1>
        <p className="ar1-end-sub">{vs} Your ghost waited until now.</p>
        <RunStrip ticks={ticks} ghost={GHOST} best={`Your best, score ${GHOST_SCORE}`} />
        <Verdict marks={checks} labels={[`Right on 9 in 10 (${Math.round(acc * 100)}%)`, `Reached ${N / 2} (${reached})`]} />

        <div className="ar1-end-row">
          <div className="ar1-end-block">
            <h2>What it changed</h2>
            <TapeMove k={axis.k} from={axis.you} to={moved ? Math.min(4, axis.you + 1) : axis.you} />
            <p>{d > 0 ? `Your ghost is now this run, score ${num(score)}.` : `Your ghost stays at ${GHOST_SCORE}.`} One run never proves a skill on its own.</p>
          </div>
          <div className="ar1-end-block">
            <h2>Next</h2>
            <p className="ar1-next">{!checks[0] ? 'Slow down a little. A wrong answer costs a point; a skip costs nothing.' : !checks[1] ? 'Keep the accuracy and push for 40.' : 'Run it again tomorrow, against this ghost.'}</p>
            <div className="ar1-end-acts">
              <button type="button" className="pill small" onClick={again}>Run it again</button>
            </div>
          </div>
        </div>
        <div className="ar1-end-out"><button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button></div>
      </section>
    </main>
  )
}

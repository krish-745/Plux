/**
 * Studio: Game, the mental maths sprint (M21: 80 in 8), on Studio's shell. It plays like the arcade game it is:
 *
 *   the count-in   3, 2, 1, Go on the scoreboard; the clock starts on Go, not on the slide.
 *   the board      one sum at a time, big, on a sunk scoreboard; the last three slide up above it, each with its mark,
 *                  so the student sees what just happened without stopping.
 *   the keys       four keycaps, 1 to 4, that press down under a finger or a key; S skips (it costs nothing). A right
 *                  answer pops +1 off the score, a wrong one −1 and the key it was on shakes.
 *   the streak     three right in a row starts a count; a wrong one ends it.
 *   the track      the whole set as one strip of ticks along the bottom, filling as the student goes.
 *
 * The ghost is the student's own best run (from the server's record), and it waits: never shown during, so it can't
 * rush them. The end is Studio's report card: this run with the ghost scanned in under it, three checks code can mark
 * (accuracy, reach, past your best), what it changed, one next step.
 *
 * The set, the key and the clock are the server's (POST /arena/sprint): the browser gets the sums and four options, sends
 * each answer in order and is told right, wrong or skipped; the score and the record are the server's too.
 */
import { useEffect, useRef, useState } from 'react'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import { toast } from '@/base/glass'
import { RollingNumber } from '@/base/motion/RollingNumber'
import { Clock, RunStrip, StudioBar, StudioReport, TapeMove, type Opponent, type StudioCheck, type Tick } from '@/base/arena'
import { answerSprint, finishSprint, startSprint, type ApiGhost, type ApiLevel, type SprintDone, type SprintRun } from './api'
import type { GoalId } from './data'
import { Loading, Notice, useMoved } from './Wait'
import { ApiError } from '@/api/client'

/** The server's own reason for a 4xx (FastAPI `detail`: a string, or an object with a message), as a sentence; null for
 *  a network error or a 5xx, where trying again can help. */
export function refusal(e: unknown): string | null {
  if (!(e instanceof ApiError) || e.status < 400 || e.status >= 500) return null
  let d: unknown = null
  try { d = (JSON.parse(e.body) as { detail?: unknown }).detail } catch { d = e.body }
  const o = d && typeof d === 'object' ? (d as Record<string, unknown>) : null
  if (o?.reason === 'disabled') return 'The sprint is switched off on this server.'
  const t = typeof d === 'string' ? d : typeof o?.message === 'string' ? o.message : typeof o?.reason === 'string' ? o.reason : ''
  const line = t.trim() || `The server said no (${e.status}).`
  return `${line.charAt(0).toUpperCase()}${line.slice(1)}${/[.?]$/.test(line) ? '' : '.'}`
}
import './studio/game.css'

const N = 80
/** a real minus, so a negative score never reads as a hyphen */
const num = (n: number) => (n < 0 ? `−${-n}` : String(n))
const COUNT = ['3', '2', '1', 'Go']
const reduce = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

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

export default function SprintRoom({ o, goal, levels, axis, onLeave }: { o: Opponent; goal: GoalId; levels: Record<string, ApiLevel>; axis: { k: string; you: number }; onLeave: () => void }) {
  const [run, setRun] = useState(0)
  const [set, setSet] = useState<SprintRun | 'loading' | 'failed'>('loading')
  const [why, setWhy] = useState<string | null>(null)
  useEffect(() => {
    let alive = true
    setSet('loading')
    setWhy(null)
    startSprint().then((r) => alive && setSet(r)).catch((e) => { if (alive) { setWhy(refusal(e)); setSet('failed') } })
    return () => { alive = false }
  }, [run])
  if (set === 'loading') return <Loading steps={[{ label: 'Setting up your sprint', secs: 1 }]} />
  /* a refusal says the server's reason and offers no retry (the same ask gets the same answer); a network miss keeps it */
  if (set === 'failed') return why
    ? <Notice title="The sprint didn’t start." line={`${why} Nothing counts.`} onLeave={onLeave} />
    : <Notice title="The sprint didn’t start." line="The server couldn’t be reached. Nothing was started and nothing counts." onRetry={() => setRun((r) => r + 1)} onLeave={onLeave} />
  return <Run key={set.run_id} o={o} goal={goal} levels={levels} axis={axis} set={set} onLeave={onLeave} again={() => setRun((r) => r + 1)} />
}

type Said = { id: number; q: string; a: number | null; t: Tick }

function Run({ goal, levels, axis, set, onLeave, again }: { o: Opponent; goal: GoalId; levels: Record<string, ApiLevel>; axis: { k: string; you: number }; set: SprintRun; onLeave: () => void; again: () => void }) {
  const items = set.items
  const ghost = set.ghost
  const total = set.seconds
  const [count, setCount] = useState(0)
  const live = count >= COUNT.length
  const [ticks, setTicks] = useState<Tick[]>(() => Array(N).fill('blank'))
  const [at, setAt] = useState(0)
  const [over, setOver] = useState(false)
  const [said, setSaid] = useState<Said[]>([])
  const [pop, setPop] = useState<{ id: number; t: Tick } | null>(null)
  const [press, setPress] = useState<{ i: number; t: Tick; id: number } | null>(null)
  const [streak, setStreak] = useState(0)
  const seq = useRef(0)
  const busy = useRef(false)
  const [result, setResult] = useState<SprintDone | 'failed' | null>(null)
  const [why, setWhy] = useState<string | null>(null)
  const left = useClock(total, live && !over)
  const score = ticks.reduce((s, t) => s + (t === 'right' ? 1 : t === 'wrong' ? -1 : 0), 0)

  /* the count-in: one beat each, then the clock */
  useEffect(() => {
    if (live) return
    const t = setTimeout(() => setCount((c) => c + 1), reduce() ? 200 : count === COUNT.length - 1 ? 520 : 680)
    return () => clearTimeout(t)
  }, [count, live])
  useEffect(() => { if (live && !over && (left === 0 || at >= N)) setOver(true) }, [left, at, over, live])

  /* each answer goes to the server in order; the sum's verdict comes back with it (the key stays there) */
  const answer = (i: number | null) => {
    if (!live || over || at >= N || busy.current) return
    busy.current = true
    const n = at
    const it = items[n]!
    answerSprint(set.run_id, n, i)
      .then(({ t }) => {
        const id = ++seq.current
        setTicks((x) => x.map((v, j) => (j === n ? t : v)))
        setSaid((s) => [...s.slice(-2), { id, q: it.q, a: i == null ? null : it.options[i]!, t }])
        setPop({ id, t })
        if (i != null) setPress({ i, t, id })
        setStreak((s) => (t === 'right' ? s + 1 : t === 'wrong' ? 0 : s))
        setAt((a) => a + 1)
      })
      .catch(() => setOver(true)) /* the clock ran out on the server, or it's gone: the run ends where it is */
      .finally(() => { busy.current = false })
  }
  /* the run is over: the server scores what it saw */
  const finish = () => finishSprint(set.run_id).then(setResult).catch((e) => { setWhy(refusal(e)); setResult('failed') })
  useEffect(() => { if (over && result === null) finish() }, [over])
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
  useEffect(() => {
    if (!press) return
    const t = setTimeout(() => setPress((p) => (p?.id === press.id ? null : p)), 220)
    return () => clearTimeout(t)
  }, [press])

  if (over && result === 'failed') return why
    ? <Notice title="Your run didn’t get scored." line={why} onLeave={onLeave} />
    : <Notice title="Your run didn’t get scored." line="The server couldn’t be reached, so nothing counts yet. Try the score again." onRetry={() => { setResult(null); finish() }} onLeave={onLeave} />
  if (over && result === null) return <Loading steps={[{ label: 'Scoring your run', secs: 1 }]} />
  if (over && result && result !== 'failed') return <End done={result} goal={goal} levels={levels} axis={axis} onLeave={onLeave} again={again} />

  const it = items[Math.min(at, N - 1)]!
  return (
    <main className="ar1-room gm1-room">
      <StudioBar
        icon="bolt"
        word="Game"
        brief={<>80 sums in 8 minutes. <b>+1 right, −1 wrong</b>, a skip costs nothing. {ghost ? <>Your best is <b>{ghost.score}</b>.</> : <>This is your first run, so it sets your ghost.</>}</>}
        onLeave={() => { onLeave(); toast('Left the sprint. It didn’t count.') }}
        end={<>
          <Clock left={left} total={total} />
          <span className="gm1-score" aria-live="off">
            <b><RollingNumber value={num(score)} /></b>
            {pop && <i key={pop.id} className="gm1-pop" data-t={pop.t} aria-hidden="true">{pop.t === 'right' ? '+1' : pop.t === 'wrong' ? '−1' : '0'}</i>}
          </span>
        </>}
      />

      <section className="gm1-stage" aria-label={live ? `Sum ${at + 1} of ${N}` : 'Get ready'}>
        <div className="gm1-board">
          <ol className="gm1-said" aria-hidden="true">
            {said.map((s, k) => (
              <li key={s.id} data-t={s.t} style={{ '--k': said.length - 1 - k } as React.CSSProperties}>
                <span>{s.q} = {s.a ?? '…'}</span>
                <Icon name={s.t === 'right' ? 'check' : s.t === 'wrong' ? 'close' : 'arrow'} size={14} />
              </li>
            ))}
          </ol>
          {live ? (
            <p className="gm1-expr" key={at} aria-live="polite">{it.q}</p>
          ) : (
            <p className="gm1-count" key={count} data-go={COUNT[count] === 'Go' ? '' : undefined}>{COUNT[count]}</p>
          )}
          <div className="gm1-meta">
            <span>{live ? `${Math.min(at + 1, N)} of ${N}` : 'Get ready'}</span>
            {streak >= 3 && <span key={streak} className="gm1-streak"><Icon name="bolt" size={13} /> {streak} in a row</span>}
          </div>
        </div>

        <div className={cx('gm1-keys', !live && 'is-wait')} role="group" aria-label="Answers">
          {it.options.map((v, i) => (
            <button
              key={`${at}-${i}`}
              type="button"
              className="gm1-key"
              data-down={press?.i === i ? press.t : undefined}
              disabled={!live}
              onClick={() => answer(i)}
            >
              <kbd>{i + 1}</kbd>
              <b>{live ? v : '·'}</b>
            </button>
          ))}
        </div>
        <div className="gm1-foot">
          <button type="button" className="pill small ghosted" disabled={!live} onClick={() => answer(null)}>Skip, costs 0 <kbd className="ui-kbd">S</kbd></button>
          <button type="button" className="pill small ghosted" disabled={!live} onClick={() => setOver(true)}>End now</button>
        </div>
      </section>

      <div className="gm1-track"><RunStrip ticks={ticks} at={live ? at : undefined} /></div>
    </main>
  )
}

function End({ done, goal, levels, axis, onLeave, again }: { done: SprintDone; goal: GoalId; levels: Record<string, ApiLevel>; axis: { k: string; you: number }; onLeave: () => void; again: () => void }) {
  const { ticks, score, reached, right, accuracy: acc } = done
  const ghost: ApiGhost | null = done.ghost
  const answered = right + done.wrong
  const d = done.past_ghost
  const moves = useMoved(goal, ['Mental maths', 'Speed'], levels, true)
  const checks: StudioCheck[] = [
    { id: 'acc', label: 'Right on 9 in 10', pass: acc >= 0.9, note: answered ? `${right} of ${answered} answered, ${Math.round(acc * 100)}%` : 'Nothing answered' },
    { id: 'reach', label: `Reached ${N / 2}`, pass: reached >= N / 2, note: `${reached} reached` },
    ...(ghost ? [{ id: 'best', label: `Past your best of ${ghost.score}`, pass: (d ?? 0) > 0, note: (d ?? 0) > 0 ? `${d} past it` : d === 0 ? 'Level with it' : `${-(d ?? 0)} short` }] : []),
  ]
  const moved = !!moves?.some((x) => x.to > x.from)
  const beat = (d ?? 0) > 0
  return (
    <main className="ar1-room is-end gm1-end">
      <StudioReport
        saved="Recorded in your Arena record"
        title={<>Score {num(score)}, {reached} reached.</>}
        sub={ghost ? <>{(d ?? 0) > 0 ? `${d} past your best.` : d === 0 ? 'Level with your best.' : `${-(d ?? 0)} short of your best.`} Your ghost waited until now.</> : <>Your first run. It is your ghost from here.</>}
        artefact={
          <div className="gm1-art">
            <RunStrip ticks={ticks as Tick[]} ghost={ghost?.ticks as Tick[] | undefined} best={ghost ? `Your best, score ${ghost.score}` : undefined} />
            <div className="gm1-moved">
              <h2>What it changed</h2>
              {moves === null ? <p>Reading your levels</p> : moves.length ? moves.map((x) => <TapeMove key={x.k} k={x.k} from={x.from} to={x.to} />) : <TapeMove k={axis.k} from={axis.you} to={axis.you} />}
              <p>{beat || !ghost ? `Your ghost is now this run, score ${num(score)}.` : `Your ghost stays at ${ghost.score}.`} {moved ? 'One run never proves a skill on its own.' : 'Your level holds until the next run.'}</p>
            </div>
          </div>
        }
        checks={checks}
        next={!checks[0]!.pass ? 'Slow down a little. A wrong answer costs a point; a skip costs nothing.' : !checks[1]!.pass ? `Keep the accuracy and push for ${N / 2}.` : 'Run it again tomorrow, against this ghost.'}
        acts={<button type="button" className="pill small accent" onClick={again}>Run it again</button>}
        onLeave={onLeave}
      />
    </main>
  )
}

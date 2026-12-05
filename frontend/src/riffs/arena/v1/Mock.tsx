/**
 * The timed mock (M4), on Arena kit v2. The pre-match was the brief and the slide was the commitment, so the room opens
 * on the first question with the clock already running. One question at a time, answered on the app's own pick rows
 * (number keys too); flag quietly; nothing saves until it's over (NB-04). The clock and the cells share one bar.
 *
 * The questions and the marking are the server's: the OA mock is GET /mock and POST /mock/answers, the OS paper a timed
 * set of past-paper questions (api.ts). The clock starts once the questions are here, not on the slide.
 *
 * The end is the peak: the cells turn over one by one, then the tape comes back with the student's own rows moving
 * (the server's level before and after), then what went wrong, each with Save (and Undo), then one next step (T222).
 */
import { useEffect, useRef, useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { AskRow, numberKey, rove } from '@/base/chat'
import { StepLoader } from '@/base/ds/States'
import { Cells, Clock, FlagKey, TapeMove, Verdict, type CellState, type Opponent } from '@/base/arena'
import { mark, saveable, type Answers } from '@/mvp/arena'
import { fetchMock, gradeMock, submitMock, toMockQuestions, type MockGrading } from '@/mvp/arenaApi'
import { isSaved, notebook, saveMistake } from '@/mvp/notebook'
import { loadPaper, paperQuestions, submitPaper, type ApiLevel, type MockQ } from './api'
import type { GoalId } from './data'
import { Loading, Notice, useMoved } from './Wait'

const GETTING = [{ label: 'Getting your questions', secs: 1 }]
const MARKING = [{ label: 'Marking your answers', secs: 1 }, { label: 'Checking them against the key', secs: 1 }]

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

interface Loaded { minutes: number; qs: MockQ[]; ready: boolean; why: string | null; practised?: number; needs?: number }

/** The OA mock is the server's own (GET /mock, POST /mock/answers); the OS paper is a timed set of past-paper questions. */
export default function MockRoom({ o, goal, levels, paper, onLeave }: { o: Opponent; goal: GoalId; levels: Record<string, ApiLevel>; paper?: string; axis: { k: string; you: number }; onLeave: () => void }) {
  const isPaper = paper === 'os-midsem'
  const [set, setSet] = useState<Loaded | 'loading' | 'failed'>('loading')
  const [again, setAgain] = useState(0)
  useEffect(() => {
    let alive = true
    setSet('loading')
    const done = (x: Loaded) => alive && setSet(x)
    const fail = () => alive && setSet('failed')
    if (isPaper) loadPaper('osmid').then((p) => done({ minutes: p.minutes, qs: paperQuestions(p.questions), ready: p.ready, why: p.why })).catch(fail)
    else fetchMock().then((m) => done({ minutes: m.minutes ?? 20, qs: toMockQuestions(m, []), ready: m.ready !== false, why: m.why ?? null, practised: m.practised, needs: m.needs })).catch(fail)
    return () => { alive = false }
  }, [isPaper, again])
  if (set === 'loading') return <Loading steps={GETTING} />
  if (set === 'failed') return <Notice title="The mock didn’t load." line="The server couldn’t be reached. Nothing was started and nothing was marked." onRetry={() => setAgain((n) => n + 1)} onLeave={onLeave} />
  if (!set.ready) {
    const left = set.needs != null && set.practised != null ? Math.max(0, set.needs - set.practised) : null
    const line = (set.why ?? 'There is nothing fresh to ask yet.') + (left ? ` Practise ${left} more on Today and it opens.` : '')
    return <Notice title="Not open yet." line={line} go={{ href: '/riffs/today/v2', label: 'Practise on Today' }} onLeave={onLeave} />
  }
  if (!set.qs.length) return <Notice title="Nothing to ask yet." line="None of this mock’s questions can be marked by code right now." onLeave={onLeave} />
  return <Live o={o} goal={goal} levels={levels} isPaper={isPaper} minutes={set.minutes} first={set.qs} onLeave={onLeave} />
}

function Live({ goal, levels, isPaper, minutes, first, onLeave }: { o: Opponent; goal: GoalId; levels: Record<string, ApiLevel>; isPaper: boolean; minutes: number; first: MockQ[]; onLeave: () => void }) {
  useTrack(notebook)
  const [qs, setQs] = useState(first)
  const total = minutes * 60
  const [phase, setPhase] = useState<'live' | 'marking' | 'failed' | 'done'>('live')
  const [at, setAt] = useState(0)
  const [answers, setAnswers] = useState<Answers>({})
  const [flags, setFlags] = useState<string[]>([])
  const [step, setStep] = useState(0)
  const left = useClock(total, phase === 'live')
  const list = useRef<HTMLDivElement>(null)
  const frozen = useRef<number | null>(null)

  const q = qs[at]!
  const cells: CellState[] = qs.map((x) => (flags.includes(x.id) ? 'flag' : answers[x.id] != null ? 'done' : 'blank'))
  const last = at === qs.length - 1

  /* the server marks it, against the key it holds, by code. A failed call keeps the answers and offers the send again. */
  const submit = async () => {
    if (phase === 'marking' || phase === 'done') return
    frozen.current ??= Math.round(total - left)
    const seconds = frozen.current
    setPhase('marking')
    setStep(0)
    const t = setTimeout(() => setStep(1), 650)
    try {
      if (isPaper) {
        const out = await submitPaper('osmid', qs.map((x) => ({ item_id: x.id, response: answers[x.id] ?? null })), seconds)
        const by = new Map(out.results.map((r) => [r.item_id, r]))
        setQs(qs.map((x) => ({ ...x, right: by.get(x.id)?.answer_index ?? -1, why: by.get(x.id)?.solution ?? '' })))
      } else {
        const grading = await submitMock(qs.map((x) => ({ item_id: x.id, response: answers[x.id] ?? null })), seconds)
        setQs(gradeMock(qs, answers, grading as MockGrading))
      }
      setPhase('done')
    } catch {
      setPhase('failed')
    } finally {
      clearTimeout(t)
    }
  }
  useEffect(() => { if (left === 0 && phase === 'live') submit() }, [left, phase])
  useEffect(() => { list.current?.querySelector<HTMLElement>('[data-row]')?.focus({ preventScroll: true }) }, [at])
  /* Enter moves on once this one is answered; on the last, it only reaches Submit (a second Enter hands it in) */
  const submitKey = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    if (phase !== 'live') return
    const key = (e: KeyboardEvent) => {
      if (e.key !== 'Enter' || e.defaultPrevented || e.metaKey || e.ctrlKey || e.altKey || e.repeat) return
      const t = e.target as HTMLElement
      if (t.closest('input, textarea, [contenteditable], .ag-dock, [role=dialog]') || t.closest('button:not([data-row])')) return
      if (answers[qs[at]!.id] == null) return
      e.preventDefault()
      if (at < qs.length - 1) setAt(at + 1)
      else submitKey.current?.focus()
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })

  if (phase !== 'live') {
    if (phase === 'failed') return <Notice title="Your answers didn’t go through." line="The server couldn’t be reached, so nothing is marked yet. Your answers are still here." onRetry={submit} onLeave={onLeave} />
    if (phase === 'marking')
      return (
        <main className="ar1-room is-end">
          <div className="ar1-marking"><StepLoader steps={MARKING} at={step} /></div>
        </main>
      )
    return <Result qs={qs} isPaper={isPaper} goal={goal} levels={levels} answers={answers} flags={flags} onLeave={onLeave} />
  }

  const pick = (i: number) => setAnswers((a) => ({ ...a, [q.id]: i }))
  return (
    <main className="ar1-room">
      <header className="ar1-bar">
        <button type="button" className="pill small ghosted" onClick={() => { onLeave(); toast('Left the mock. It didn’t count.') }}>
          <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> Leave
        </button>
        <div className="ar1-bar-mid">
          <Clock left={left} total={total} />
          <Cells cells={cells} at={at} onGo={setAt} />
        </div>
        <div className="ar1-bar-end">
          <span className="ar1-closed"><Icon name="lock" size={14} /> Notebook closed</span>
        </div>
      </header>

      <section className="ar1-q" key={q.id} aria-labelledby="ar1-qtext">
        <p className="ar1-q-meta">Question {at + 1} of {qs.length} · {q.skill}</p>
        <h2 id="ar1-qtext">{q.q}</h2>
        <div
          ref={list}
          className="cht-rows ar1-opts"
          role="radiogroup"
          aria-labelledby="ar1-qtext"
          onKeyDown={(e) => { rove(e, list.current); numberKey(e, q.options.length, pick) }}
        >
          {q.options.map((opt, i) => (
            <AskRow key={opt} opt={{ id: String(i), label: opt }} i={i} on={answers[q.id] === i} onPress={() => pick(i)} />
          ))}
        </div>
        <footer className="ar1-q-foot">
          <FlagKey on={flags.includes(q.id)} onToggle={() => setFlags((f) => (f.includes(q.id) ? f.filter((x) => x !== q.id) : [...f, q.id]))} />
          <span className="ar1-grow" />
          {at > 0 && <button type="button" className="pill small ghosted" onClick={() => setAt(at - 1)}>Back</button>}
          {last
            ? <button ref={submitKey} type="button" className="pill matte accent" onClick={submit}>Submit {Object.keys(answers).length} of {qs.length}</button>
            : <button type="button" className="pill matte" onClick={() => setAt(at + 1)}>Next <kbd className="ui-kbd">↵</kbd></button>}
        </footer>
      </section>
    </main>
  )
}

function Result({ qs, isPaper, goal, levels, answers, flags, onLeave }: { qs: MockQ[]; isPaper: boolean; goal: GoalId; levels: Record<string, ApiLevel>; answers: Answers; flags: string[]; onLeave: () => void }) {
  const m = mark(qs, answers)
  const keep = saveable(qs, answers, flags)
  const worst = qs.find((q) => m.wrong.includes(q.id))
  const head = m.right === m.of ? `${m.of} of ${m.of}. Clean.` : `${m.right} of ${m.of}. ${worst?.skill ?? 'One'} went wrong.`
  /* what it changed: the server's level on each axis this run scored, before it and now */
  const moves = useMoved(goal, ['Problem solving', 'Speed'], levels, true)
  const moved = !!moves?.some((x) => x.to > x.from)
  const unsave = (id: string) => { notebook.blocks = notebook.blocks.filter((b) => b.src !== id) }
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end">
        <h1>{head}</h1>
        <Verdict marks={qs.map((q) => !m.wrong.includes(q.id))} labels={qs.map((q) => q.skill)} />

        <div className="ar1-end-row">
          <div className="ar1-end-block">
            <h2>What it changed</h2>
            {moves === null ? <p className="ar1-end-sub">Reading your levels</p> : moves.map((x) => <TapeMove key={x.k} k={x.k} from={x.from} to={x.to} />)}
            <p>{isPaper ? 'Marked by code and recorded as practice, so it never lifts a level past Solid.' : moved ? `${m.right} checks toward proof on the OA mock. One run never proves a skill on its own.` : 'Marked by code and recorded. Your level holds until the next run.'}</p>
          </div>
          {worst && (
            <div className="ar1-end-block">
              <h2>Next</h2>
              <p className="ar1-next">Two minutes on {worst.skill.toLowerCase()}, before tomorrow’s step.</p>
              <div className="ar1-end-acts">
                <a className="pill small" href="/riffs/today/v2">See your plan on Today</a>
                <a className="pill small ghosted" href="/riffs/notebook/v1"><Icon name="book" size={14} /> Open Notebook</a>
              </div>
            </div>
          )}
        </div>

        {keep.length > 0 && (
          <div className="ar1-keep">
            <h2>Keep what went wrong</h2>
            <ul>
              {keep.map((q) => {
                const saved = isSaved(q.id)
                const yours = answers[q.id]
                return (
                  <li key={q.id} className={cx('ar1-keep-row', saved && 'is-saved')}>
                    <span className="ar1-keep-q">
                      <b>{q.q}</b>
                      <small>{yours == null ? 'No answer' : `You: ${q.options[yours]}`} · Right: {q.options[q.right] ?? 'not shown'}{flags.includes(q.id) ? ' · Flagged' : ''}</small>
                    </span>
                    {saved
                      ? <button type="button" className="pill small ghosted" onClick={() => unsave(q.id)}><Icon name="check" size={14} /> Saved · Undo</button>
                      : <button type="button" className="pill small" onClick={() => saveMistake(q, yours)}>Save</button>}
                  </li>
                )
              })}
            </ul>
          </div>
        )}

        <div className="ar1-end-out">
          <button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button>
        </div>
      </section>
    </main>
  )
}

/**
 * The timed mock (M4), on Arena kit v2. The pre-match was the brief and the slide was the commitment, so the room opens
 * on the first question with the clock already running. One question at a time, answered on the app's own pick rows
 * (number keys too) or typed (a numeric item); flag quietly; nothing saves until it's over (NB-04). The clock and the
 * cells share one bar.
 *
 * The questions and the marking are the server's: the OA mock is GET /mock and POST /mock/answers on the server's
 * minutes, the OS paper a timed set of past-paper questions on its own route and its own clock (arenaApi.ts). The clock
 * starts once the questions are here, not on the slide, and they are fixed for the run. A refused or dropped submit
 * keeps the room open with the answers and says why; nothing is marked until a 2xx.
 *
 * The end is the peak: the cells turn over one by one, then the tape comes back with the student's own rows moving
 * (the server's level before and after), then what went wrong, each with Save (and Undo), then one next step (T222).
 */
import MathText from '@/base/MathText'
import { useEffect, useRef, useState } from 'react'
import { lockNotebook, unlockNotebook } from '@/mvp/notebook-lock'
import { NotebookPaneButton } from '@/riffs/notebook/v2/Pane'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { placeHref } from '@/base/places'
import { AskRow, numberKey, rove } from '@/base/chat'
import { Cells, Clock, FlagKey, TapeMove, Verdict, type CellState, type Opponent } from '@/base/arena'
import {
  fetchMock, fetchPaper, given, isClosedPaper, paperAfter409, gradeMock, gradesOf, markLive, paperRoom, pickText, rightText, saveableLive, submitError, submitLive,
  toMockQuestions, type Grades, type LiveQ, type Picks,
} from '@/mvp/arenaApi'
import { isSaved, isUnsent, notebook, unkeep } from '@/mvp/notebook'
import SaveToNotebook from '@/base/SaveToNotebook'
import type { ApiLevel } from './api'
import type { GoalId } from './data'
import { Loading, Notice, useMoved } from './Wait'

const GETTING = [{ label: 'Getting your questions', secs: 1 }]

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

interface Loaded { minutes: number; qs: LiveQ[]; ready: boolean; why: string | null; room: string | null; practised?: number; needs?: number }

/** The OA mock is the server's own (GET /mock, POST /mock/answers); the OS paper is a timed set of past-paper questions. */
export default function MockRoom({ o, goal, levels, paper, onLeave }: { o: Opponent; goal: GoalId; levels: Record<string, ApiLevel>; paper?: string; axis: { k: string; you: number }; onLeave: () => void }) {
  const room = paperRoom(paper)
  const [set, setSet] = useState<Loaded | 'loading' | 'failed'>('loading')
  const [again, setAgain] = useState(0)
  useEffect(() => {
    let alive = true
    setSet('loading')
    const done = (x: Loaded) => alive && setSet(x)
    const fail = () => alive && setSet('failed')
    if (room) fetchPaper(room).then((p) => done({ minutes: p.minutes, qs: toMockQuestions(p), ready: p.ready !== false, why: p.why ?? null, room })).catch(fail)
    else fetchMock().then((m) => done({ minutes: m.minutes ?? 20, qs: toMockQuestions(m), ready: m.ready !== false, why: m.why ?? null, room: null, practised: m.practised, needs: m.needs })).catch(fail)
    return () => { alive = false }
  }, [room, again])
  if (set === 'loading') return <Loading steps={GETTING} />
  if (set === 'failed') return <Notice title="The mock didn’t load." line="The server couldn’t be reached. Nothing was started and nothing was marked." onRetry={() => setAgain((n) => n + 1)} onLeave={onLeave} />
  /* C34: the server's own why when the mock is closed; no sample run stands in for it, so nothing uncounted looks counted.
     When the server says how many practised topics open it, say how many are left and point at where they're practised. */
  if (!set.ready) {
    const left = set.needs != null && set.practised != null ? Math.max(0, set.needs - set.practised) : null
    const line = (set.why ?? 'There is nothing fresh to ask yet.') + (left ? ` Practise ${left} more on Today and it opens.` : '')
    return <Notice title="Not open yet." line={line} go={{ href: placeHref('today'), label: 'Practise on Today' }} onLeave={onLeave} />
  }
  if (!set.qs.length) return <Notice title="Nothing to ask yet." line="None of this mock’s questions can be marked by code right now." onLeave={onLeave} />
  return <Live o={o} goal={goal} levels={levels} room={set.room} minutes={set.minutes} first={set.qs} onLeave={onLeave} />
}

function Live({ goal, levels, room, minutes, first, onLeave }: { o: Opponent; goal: GoalId; levels: Record<string, ApiLevel>; room: string | null; minutes: number; first: LiveQ[]; onLeave: () => void }) {
  useTrack(notebook)
  /* the questions are fixed when the room opens: only the server's grading replaces them, after a 2xx */
  const [qs, setQs] = useState(first)
  const [grades, setGrades] = useState<Grades>(null)
  const total = minutes * 60
  const [phase, setPhase] = useState<'live' | 'done'>('live')
  useEffect(() => { if (phase === 'live') { lockNotebook('mock'); return unlockNotebook } }, [phase]) // NB-06: closed during the timed mock
  const [failed, setFailed] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  const inFlight = useRef(false)
  const opened = useRef(Date.now())
  const [at, setAt] = useState(0)
  const [answers, setAnswers] = useState<Picks>({})
  const [flags, setFlags] = useState<string[]>([])
  const left = useClock(total, phase === 'live')
  const list = useRef<HTMLDivElement>(null)

  const q = qs[at]!
  const cells: CellState[] = qs.map((x) => (flags.includes(x.id) ? 'flag' : given(answers[x.id]) ? 'done' : 'blank'))
  const last = at === qs.length - 1

  /* Marked by the server only, against the key it holds. The room stays live while it posts (the clock keeps its start),
     so a retry sends the real elapsed time, and a refusal or a dropped line keeps the test open with the answers. */
  const submit = async () => {
    if (inFlight.current || phase !== 'live') return
    inFlight.current = true
    setSending(true)
    setFailed(null)
    try {
      const grading = await submitLive({ live: true, qs, room }, answers, total - left)
      setQs(gradeMock(qs, answers, grading))
      setGrades(gradesOf(grading))
      setPhase('done')
    } catch (e) {
      setFailed(isClosedPaper(e, room) ? await paperAfter409(room!, opened.current) : submitError(e))
    } finally {
      inFlight.current = false
      setSending(false)
    }
  }
  /* the clock runs out once: a failed post at time-out waits for Try again, it doesn't loop */
  const timedOut = useRef(false)
  useEffect(() => {
    if (left === 0 && phase === 'live' && !timedOut.current) {
      timedOut.current = true
      submit()
    }
  }, [left, phase])
  useEffect(() => { list.current?.querySelector<HTMLElement>('[data-row]')?.focus({ preventScroll: true }) }, [at])
  /* Enter moves on once this one is answered; on the last, it only reaches Submit (a second Enter hands it in) */
  const submitKey = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    if (phase !== 'live') return
    const key = (e: KeyboardEvent) => {
      if (e.key !== 'Enter' || e.defaultPrevented || e.metaKey || e.ctrlKey || e.altKey || e.repeat) return
      const t = e.target as HTMLElement
      if (t.closest('input, textarea, [contenteditable], .ag-dock, [role=dialog]') || t.closest('button:not([data-row])')) return
      if (!given(answers[qs[at]!.id])) return
      e.preventDefault()
      if (at < qs.length - 1) setAt(at + 1)
      else submitKey.current?.focus()
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })

  if (phase === 'done') return <Result qs={qs} grades={grades} isPaper={!!room} goal={goal} levels={levels} answers={answers} flags={flags} onLeave={onLeave} />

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
        <h2 id="ar1-qtext" style={{ whiteSpace: 'pre-line' }}><MathText text={q.q} /></h2>
        {q.format === 'numeric' ? (
          <div className="mv-type">
            <input
              className="ui-input"
              inputMode="decimal"
              autoComplete="off"
              aria-labelledby="ar1-qtext"
              placeholder="Type a number"
              value={typeof answers[q.id] === 'string' ? (answers[q.id] as string) : ''}
              onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))}
            />
          </div>
        ) : (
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
        )}
        {failed && <p className="ar1-q-meta" role="alert"><b>Not marked.</b> {failed}</p>}
        {failed && !last && <button type="button" className="pill small matte accent" disabled={sending} onClick={submit}>Try again</button>}
        <footer className="ar1-q-foot">
          <FlagKey on={flags.includes(q.id)} onToggle={() => setFlags((f) => (f.includes(q.id) ? f.filter((x) => x !== q.id) : [...f, q.id]))} />
          <span className="ar1-grow" />
          {at > 0 && <button type="button" className="pill small ghosted" onClick={() => setAt(at - 1)}>Back</button>}
          {last
            ? <button ref={submitKey} type="button" className="pill matte accent" disabled={sending} onClick={submit}>{sending ? 'Marking…' : failed ? 'Try again' : `Submit ${qs.filter((x) => given(answers[x.id])).length} of ${qs.length}`}</button>
            : <button type="button" className="pill matte" onClick={() => setAt(at + 1)}>Next <kbd className="ui-kbd">↵</kbd></button>}
        </footer>
      </section>
    </main>
  )
}

function Result({ qs, grades, isPaper, goal, levels, answers, flags, onLeave }: { qs: LiveQ[]; grades: Grades; isPaper: boolean; goal: GoalId; levels: Record<string, ApiLevel>; answers: Picks; flags: string[]; onLeave: () => void }) {
  const m = markLive(qs, answers, grades)
  const keep = saveableLive(qs, answers, flags, grades)
  const worst = qs.find((q) => m.wrong.includes(q.id))
  const head = m.right === m.of ? `${m.of} of ${m.of}. Clean.` : `${m.right} of ${m.of}. ${worst?.skill ?? 'One'} went wrong.`
  /* what it changed: the server's level on each axis this run scored, before it and now */
  const moves = useMoved(goal, ['Problem solving', 'Speed'], levels, true)
  const moved = !!moves?.some((x) => x.to > x.from)
  useTrack(notebook)
  const unsave = (id: string) => { void unkeep(id) }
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
                <a className="pill small" href={placeHref('today')}>See your plan on Today</a>
                <a className="pill small ghosted" href={placeHref('notebook')}><Icon name="book" size={14} /> Open Notebook</a>
                <NotebookPaneButton skill={worst.skill} label="Beside this" />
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
                const yours = pickText(q, answers[q.id])
                return (
                  <li key={q.id} className={cx('ar1-keep-row', saved && 'is-saved')}>
                    <span className="ar1-keep-q">
                      <b><MathText text={q.q} /></b>
                      <small>{yours == null ? 'No answer' : `You: ${yours}`} · Right: {rightText(q) ?? 'not shown'}{flags.includes(q.id) ? ' · Flagged' : ''}</small>
                    </span>
                    {/* NB-04: this is the result, after the run is marked, so nothing here is timed. A typed answer saves as words. The source is the item id, the key every mock save uses. */}
                    <SaveToNotebook item={{ source: q.id, skill: q.skill, kind: 'question', author: 'verbatim', text: q.q, from: `Arena · ${isPaper ? 'past-paper mock' : 'OA mock'}${flags.includes(q.id) ? ', flagged' : ''}`, extra: { yours: yours ?? 'No answer', right: rightText(q) ?? '', ...(q.format === 'mcq' && q.right >= 0 ? { options: q.options, answer: q.right } : {}) } }} />
                    {saved && <button type="button" className="pill small ghosted" onClick={() => unsave(q.id)}>{isUnsent(q.id) ? 'Not saved yet · Undo' : 'Undo'}</button>}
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

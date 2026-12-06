'use client'
/**
 * Arena (#arena): prove it under real conditions (PRD v2 §3.14). The home shows the next scheduled mock (MOCK-01), what's
 * offered for the goal (MOD-11) and past results with feedback. Each room is a sub-route and a session with a shape:
 * a brief, the live part, then grading and a report (design skill, "sessions have a shape").
 *   #arena/mock            the timed mock (M4): flag quietly, no saving until it's over (NB-04)
 *   #arena/room/<id>       an interview or role play (M5, M6): Plux steps out, plays the part, steps back
 *   #arena/practice/<id>   practice with free hints (R-034, R-130), labelled by source
 * The voice is a script. Holding to talk plays the sample student's answer; nothing listens (VOX-06, PS §5).
 */
import { toast } from '@/base/glass'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { useFollowEnd } from '@/agent/follow'
import { JumpRail } from '@/agent/JumpRail'
import type { Exchange } from './arena'
import { add } from './log'
import Icon from '@/base/Icon'
import { Character, MockFlag, PastResults, RubricReport, SaveMistake, ScenarioCard, TalkControl, Timer, Transcript, TurnCount, clock, type TalkState, type Turn } from '@/base/ds/Arena'
import { StepLoader } from '@/base/ds/States'
import { Keys, Lock, Mic, Tick } from '@/base/ds/glyphs'
import { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { VoiceOrb } from '@/agent/VoiceRoom'
import { mvpDials } from './mvpDialState'
import { GOAL, GRADING_STEPS, HINT_RUNGS, MOCK, OA, PRACTICE, type PracticeQ, REFLEX, ROOMS, addResult, arena, roomById, sessionOf } from './arena'
import { isSaved, notebook, saveMistake } from './notebook'
import { StudioRoom, StudioShelf } from './StudioRooms'
import './places.css'
import { Deal } from '@/base/motion/Deal'
import { ApiError, liveOr } from '@/api/client'
import { answerRapid, gateForms, gateRead, gateSave, gateStart, gateSubmit, marksText, quantAct, quantForms, quantPlayable, quantRead, quantStart, rapidNext, toRapidStep, writeError, type GateForm, type GateState, type QuantState, type RapidStep, type RapidVerdict } from './arenaApi'
import { given, gradeMock, gradesOf, isRight, markLive, pickText, rightText, saveableLive, sprintLive, submitError, submitLive, isLivePaper, paperRoom, useLiveMock, checkDesk, deskError, fetchArena, fetchLoopDesk, loopAnswer, loopFinish, loopHint, loopNext, rightIndex, LOOP_MODE_LINE, type LoopAsk, type LoopDesk as LoopDeskInfo, type LoopResult, isClosedPaper, paperAfter409, toPastResults, deskHint, deskQuestions, fetchDesk, finishDesk, type DeskCheck, type DeskTry, type Grades, type LiveQ, type Picks } from './arenaApi'

/** The part of the hash after `#arena/`, kept live. */
function useSub() {
  const read = () => location.hash.slice(1).split('/').slice(1)
  const [sub, setSub] = useState(read)
  useEffect(() => {
    const on = () => setSub(read())
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return sub
}

export default function ArenaScreen() {
  const [kind, id] = useSub()
  if (kind === 'mock') return <MockRoom key={`mock-${id ?? ''}`} paper={id} />
  if (kind === 'room' && id && roomById(id)) return <TalkRoom key={id} id={id} />
  if (kind === 'practice') return <PracticeRoom key={id ?? 'trees'} room={id ?? 'trees'} />
  if (kind === 'studio') return <StudioRoom key={id ?? ''} ws={id} Bar={RoomBar} />
  if (kind === 'rapid') return <RapidRoom />
  if (kind === 'gate') return <GateRoom key={id ?? ''} form={id} />
  if (kind === 'quant') return <QuantRoom key={id ?? ''} form={id} />
  return <ArenaHome />
}

/* =====================================================================================
   Home
   ===================================================================================== */

function ArenaHome() {
  useTrack(arena)
  const [more, setMore] = useState(false)
  const offered = ROOMS.filter((r) => r.offer !== 'ask')
  const asked = ROOMS.filter((r) => r.offer === 'ask')
  const go = (r: (typeof ROOMS)[number]) => (location.hash = r.kind === 'practice' ? `arena/practice/${r.id}` : `arena/room/${r.id}`)
  // Past results are the server's record (GET /arena `played`), plus anything this visit added from a room the server
  // doesn't keep (the scripted talk rooms). With the server down, the sample list stays.
  const [record, setRecord] = useState<ReturnType<typeof toPastResults> | null>(null)
  useEffect(() => {
    let alive = true
    liveOr(fetchArena, null, 'arena record').then(({ data, live }) => alive && live && setRecord(toPastResults(data?.played)))
    return () => {
      alive = false
    }
  }, [])
  const past = record ? [...arena.results.filter((r) => r.when === 'Just now'), ...record] : arena.results
  // T264: the GATE and Quant tests show only when the server lists a form for them (both are off on some stacks).
  const [tests, setTests] = useState<{ gate: boolean; quant: boolean }>({ gate: false, quant: false })
  useEffect(() => {
    let alive = true
    Promise.allSettled([gateForms(), quantForms()]).then(([g, q]) => {
      if (alive) setTests({ gate: g.status === 'fulfilled' && g.value.length > 0, quant: q.status === 'fulfilled' && q.value.length > 0 })
    })
    return () => {
      alive = false
    }
  }, [])
  return (
    <main className="scene mv-place mv-arena">
      <header className="mv-place-head">
        <h1>Prove it under pressure</h1>
        <p>Mocks and interviews picked for your goal. Ask for any other.</p>
      </header>

      {/* MOCK-01: the plan places the mock before the real date, and makes the first one short. */}
      <section className="mv-next an-raised" aria-label="Up next">
        <div className="mv-next-copy">
          <h2>{OA.title}</h2>
          <p>
            {OA.questions} questions, {OA.mins} minutes, marked by code. Your notebook stays closed until you submit.
          </p>
          <div className="mv-next-chips">
            <span className="an-chip is-when">
              <Icon name="clock" size={14} /> {OA.daysTo} days before your OA, {OA.window}
            </span>
            <span className="an-chip">
              <Lock /> Notebook closed
            </span>
            <span className="an-chip">Flag, save after</span>
            <span className="an-chip">Counts as proof</span>
          </div>
          <a className="pill go accent" href="#arena/mock">
            Start the mock <span aria-hidden="true">→</span>
          </a>
        </div>
        <div className="mv-next-stub" aria-hidden="true">
          <span className="an-timer-face an-sunk">{clock(OA.mins * 60)}</span>
          <span className="mv-stub-pips">
            {MOCK.map((q) => (
              <i key={q.id} />
            ))}
          </span>
          <small>{OA.questions} questions</small>
        </div>
      </section>

      <section className="mv-sec" aria-labelledby="ar-offer">
        <div className="mv-sec-head">
          <h2 id="ar-offer">Picked for {GOAL.toLowerCase()}</h2>
          <button type="button" className="mv-sec-link" aria-expanded={more} onClick={() => setMore((m) => !m)}>
            {more ? 'Hide the others' : `${asked.length} more on request`}
          </button>
        </div>
        {/* The picked rooms are dealt onto the table as Arena opens. */}
        <Deal className="mv-rooms" from="left">
          {offered.map((r) => (
            <ScenarioCard key={r.id} role={r.role} brief={r.brief} chips={r.chips} primary={false} cap={r.kind !== 'practice'} foot={r.kind === 'practice' ? 'Text, at your pace' : undefined} onStart={() => go(r)} />
          ))}
          {more && asked.map((r) => <ScenarioCard key={r.id} role={r.role} brief={r.brief} chips={r.chips} state="not-offered" onStart={() => go(r)} />)}
        </Deal>
      </section>

      <section className="mv-sec" aria-labelledby="ar-live">
        <div className="mv-sec-head">
          <h2 id="ar-live">Quick checks</h2>
          <span className="an-meta">Marked by Funda’s server</span>
        </div>
        <div className="mv-rooms">
          <ScenarioCard role={{ glyph: 'R', icon: 'bolt', title: 'Rapid fire', who: 'Three to eight quick questions' }} brief="Questions on your goal, one at a time. It runs once and sets where you start." chips={['No hints', 'Once']} primary={false} cap={false} onStart={() => (location.hash = 'arena/rapid')} />
          {tests.gate && <ScenarioCard role={{ glyph: 'G', icon: 'checked-doc', title: 'GATE mock', who: 'A full paper, draft' }} brief="A paper in the GATE format. Every answer saves as you go." chips={['180 min', 'Numeric answers']} primary={false} cap={false} onStart={() => (location.hash = 'arena/gate')} />}
          {tests.quant && <ScenarioCard role={{ glyph: 'Q', icon: 'calculator', title: 'Quant online test', who: 'The reported format' }} brief="Timed sections, then a market-making game." chips={['Timed', 'No going back']} primary={false} cap={false} onStart={() => (location.hash = 'arena/quant')} />}
        </div>
      </section>

      <StudioShelf />

      <section className="mv-sec" aria-labelledby="ar-past">
        <div className="mv-sec-head">
          <h2 id="ar-past">Past results</h2>
          <span className="an-meta">Interviews count as practice until graders agree with people</span>
        </div>
        <PastResults results={past} onOpen={(r) => r.title.startsWith('Technical') && (location.hash = 'arena/room/tech/report')} />
      </section>
    </main>
  )
}

/* =====================================================================================
   The room's chrome: one bar across the top, Leave on the left (no tab bar in a session)
   ===================================================================================== */

function RoomBar({ children, leave = 'Leave' }: { children?: React.ReactNode; leave?: string }) {
  return (
    <header className="mv-room-bar">
      <a className="pill small ghosted" href="#arena">
        <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> {leave}
      </a>
      <div className="mv-room-bar-mid">{children}</div>
    </header>
  )
}

/** Counts down once a second while `on`. */
function useCountdown(total: number, on: boolean) {
  const [left, setLeft] = useState(total)
  useEffect(() => {
    if (!on) return
    setLeft(total)
    const t = window.setInterval(() => setLeft((l) => Math.max(0, l - 1)), 1000)
    return () => window.clearInterval(t)
  }, [on, total])
  return left
}

/* =====================================================================================
   Timed mock (M4): brief → live → results
   ===================================================================================== */

function MockRoom({ paper }: { paper?: string }) {
  useTrack(notebook)
  const mock = useLiveMock(paper)
  const set = mock.set
  const [graded, setGraded] = useState<LiveQ[] | null>(null)
  const MOCK = graded ?? mock.qs
  const [grades, setGrades] = useState<Grades>(null)
  const [phase, setPhase] = useState<'ready' | 'live' | 'results'>('ready')
  const [at, setAt] = useState(0)
  const [answers, setAnswers] = useState<Picks>({})
  const [flagged, setFlagged] = useState<string[]>([])
  const [added, setAdded] = useState(false)
  const [sending, setSending] = useState(false)
  const [failed, setFailed] = useState<string | null>(null)
  const inFlight = useRef(false)
  const left = useCountdown(set.mins * 60, phase === 'live')
  useEffect(() => {
    if (phase === 'live' && left === 0) submit()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [left, phase])
  const q = MOCK[at]!
  const done = MOCK.filter((x) => given(answers[x.id])).length

  const opened = useRef(Date.now())
  function start() {
    opened.current = Date.now()
    mock.lock() // the questions can't change under a running test
    setPhase('live')
  }

  async function submit() {
    if (inFlight.current) return
    let gradesNow: Grades = null
    let qs = MOCK
    if (mock.live) {
      // The live mock is marked by the server only. If that fails, the test stays open with the answers kept.
      inFlight.current = true
      setSending(true)
      setFailed(null)
      try {
        const grading = await submitLive(mock, answers, set.mins * 60 - left)
        qs = gradeMock(MOCK, answers, grading)
        gradesNow = gradesOf(grading)
      } catch (e) {
        setFailed(isClosedPaper(e, mock.room) ? await paperAfter409(mock.room!, opened.current) : submitError(e))
        return
      } finally {
        inFlight.current = false
        setSending(false)
      }
      setGraded(qs)
      setGrades(gradesNow)
    }
    const m = markLive(qs, answers, gradesNow)
    // A live run is recorded by the server and Past results reads it back (GET /arena); only the sample run is kept here,
    // in memory, so nothing is listed twice.
    if (!mock.live) addResult({ room: 'oa', title: set.result, state: 'done', agreed: `${m.right} of ${m.of} right`, level: Math.max(1, Math.round((m.right / m.of) * 4)) })
    setPhase('results')
    window.scrollTo(0, 0)
  }

  if (phase === 'ready') {
    return (
      <main className="mv-room mv-mock">
        <RoomBar />
        <section className="mv-brief an-raised" aria-label="Before you start">
          <h1>{set.title}</h1>
          <ul className="mv-rules">
            <li>
              <b>{MOCK.length}</b> questions
            </li>
            <li>
              <b>{set.mins}</b> minutes
            </li>
            <li>
              <b>
                <Lock />
              </b>
              Notebook closed
            </li>
            <li>
              <b>
                <Icon name="flag" size={16} />
              </b>
              Flag now, save after
            </li>
          </ul>
          {/* C34: the server said why the live mock is closed, so this run is the sample and counts for nothing */}
          {mock.why && (
            <p className="mv-verdict is-wrong" role="status">
              <b>Your live mock isn’t open yet.</b> {mock.why} You can still try these sample questions. They don’t count.
            </p>
          )}
          <p className="mv-brief-plux">
            <MascotIcon size={22} className="an-plux" /> Short on purpose. The real one is in {set.daysTo} days.
          </p>
          <button type="button" className="pill go accent" onClick={start}>
            Start · {set.mins} min <span aria-hidden="true">→</span>
          </button>
        </section>
      </main>
    )
  }

  if (phase === 'live') {
    const last = at === MOCK.length - 1
    return (
      <main className="mv-room mv-mock">
        <RoomBar leave="Quit">
          <span className="an-chip">
            <Lock /> Notebook closed
          </span>
          {/* started before the server answered, or with the server down: say so, nothing will be posted */}
          {!mock.live && (isLivePaper(paper) || !!paperRoom(paper)) && <span className="an-chip is-warn">Sample questions, not counted</span>}
          <Timer left={left} total={set.mins * 60} />
        </RoomBar>
        <section className="mv-q-wrap">
          <nav className="mv-q-nav" aria-label="Questions">
            {MOCK.map((x, i) => (
              <button key={x.id} type="button" className={cx('mv-q-pip', { on: i === at, done: given(answers[x.id]), flag: flagged.includes(x.id) })} aria-current={i === at ? 'step' : undefined} aria-label={`Question ${i + 1}${given(answers[x.id]) ? ', answered' : ''}${flagged.includes(x.id) ? ', flagged' : ''}`} onClick={() => setAt(i)}>
                {i + 1}
              </button>
            ))}
          </nav>
          <article key={q.id} className="mv-q an-raised" aria-labelledby={`q-${q.id}`}>
            <div className="mv-q-top">
              <span className="an-meta">
                Question {at + 1} of {MOCK.length}
              </span>
              {/* T279 row 12: this flag is the student's own "come back to it" mark, kept until Save. It is not
                  POST /api/items/{id}/flag, which reports a broken question and can hold it from every student. */}
              <MockFlag flagged={flagged.includes(q.id)} onToggle={() => setFlagged((f) => (f.includes(q.id) ? f.filter((x) => x !== q.id) : [...f, q.id]))} />
            </div>
            <h2 id={`q-${q.id}`} style={{ whiteSpace: 'pre-line' }}>{q.q}</h2>
            {q.format === 'numeric' ? (
              <div className="mv-type">
                <input
                  className="ui-input"
                  inputMode="decimal"
                  autoComplete="off"
                  aria-labelledby={`q-${q.id}`}
                  placeholder="Type a number"
                  value={typeof answers[q.id] === 'string' ? (answers[q.id] as string) : ''}
                  onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))}
                />
              </div>
            ) : (
              <div className="mv-opts-grid" role="radiogroup" aria-labelledby={`q-${q.id}`}>
                {q.options.map((o, i) => (
                  <button key={o} type="button" role="radio" aria-checked={answers[q.id] === i} className="mv-opt" onClick={() => setAnswers((a) => ({ ...a, [q.id]: i }))}>
                    <span className="mv-opt-key" aria-hidden="true">
                      {'ABCDEFGH'[i]}
                    </span>
                    {o}
                  </button>
                ))}
              </div>
            )}
          </article>
          {failed && (
            <p className="mv-verdict is-wrong" role="alert">
              <b>Not marked.</b> {failed}
            </p>
          )}
          <footer className="mv-q-foot">
            <button type="button" className="pill ghosted" disabled={at === 0} onClick={() => setAt((a) => a - 1)}>
              Back
            </button>
            <span className="an-meta">
              {done} of {MOCK.length} answered
            </span>
            {last || failed ? (
              <button type="button" className="pill accent" disabled={sending} onClick={submit}>
                {sending ? 'Marking…' : failed ? 'Try again' : 'Submit'}
              </button>
            ) : (
              <button type="button" className="pill accent" onClick={() => setAt((a) => a + 1)}>
                Next
              </button>
            )}
          </footer>
        </section>
      </main>
    )
  }

  const m = markLive(MOCK, answers, grades)
  const toSave = saveableLive(MOCK, answers, flagged, grades)
  const sprint = sprintLive(MOCK, answers, grades)
  return (
    <main className="mv-room mv-mock is-results">
      <RoomBar leave="Arena" />
      <section className="mv-score an-raised" aria-label="Your result">
        <div className="mv-score-num">
          <b>{m.right}</b>
          <span>of {m.of}</span>
        </div>
        <div className="mv-score-copy">
          <h1>{m.right === m.of ? `All ${m.of}. First try.` : m.right >= 3 ? `${m.of - m.right} to fix before ${set.window}` : `${MOCK.find((x) => x.id === m.wrong[0])?.skill} needs a sprint`}</h1>
          <div className="mv-score-strip" aria-label="Each question">
            {MOCK.map((x, i) => {
              const ok = isRight(x, answers, grades)
              return (
                <span key={x.id} className={cx('mv-strip-q', ok ? 'is-right' : 'is-wrong')}>
                  {ok ? <Tick /> : <i aria-hidden="true">×</i>}
                  <b>{i + 1}</b> {x.skill}
                </span>
              )
            })}
          </div>
        </div>
        {sprint && (
          <div className="mv-sprint an-quiet">
            <MascotIcon size={22} className="an-plux" />
            <p>
              <b>
                {sprint.skill} sprint, {sprint.days} days
              </b>
              <span>Before your {set.short}. Your plan moves only if you say yes.</span>
            </p>
            {added ? (
              <span className="ui-status" data-state="done">
                Proposed
              </span>
            ) : (
              <button type="button" className="pill small accent" onClick={() => (proposeSprint(sprint.skill, sprint.days), setAdded(true), toast.success('Proposed', { description: 'It waits on Today for your yes.', action: { label: 'See it', onAction: () => (location.hash = 'today') } }))}>
                Add to plan
              </button>
            )}
          </div>
        )}
      </section>

      <section className="mv-sec" aria-labelledby="mk-save">
        <div className="mv-sec-head">
          <h2 id="mk-save">{toSave.length ? 'Keep what went wrong' : 'Nothing to keep'}</h2>
          <span className="an-meta">{toSave.length ? 'Wrong or flagged. Saved with the right answer' : 'No wrong answers and nothing flagged'}</span>
        </div>
        <div className="mv-saves">
          {toSave.map((x) => {
            const ok = isRight(x, answers, grades)
            const yours = pickText(x, answers[x.id])
            return (
              <div key={x.id} className="mv-save">
                <div className="mv-save-tags">
                  <span className="an-chip">{x.skill}</span>
                  {flagged.includes(x.id) && <span className="an-chip">Flagged</span>}
                  {ok ? <span className="an-chip">Right</span> : <span className="an-chip is-warn">You said {yours == null ? 'nothing' : lower(yours)}</span>}
                </div>
                {/* GAP: saveMistake() (notebook.ts, localStorage) takes an option index, so a typed answer has no Save yet;
                    the notebook routes aren't mounted (backend, WIRED A-157). */}
                {x.format === 'mcq' && x.right >= 0 && <SaveMistake q={x.q} saved={isSaved(x.id)} onSave={() => saveMistake(x, typeof answers[x.id] === 'number' ? (answers[x.id] as number) : undefined)} />}
                <p className="mv-save-why">
                  <b>{rightText(x) ?? 'Answer not shown'}.</b> {x.why} <span className="an-meta">{x.source}</span>
                </p>
              </div>
            )
          })}
        </div>
        <div className="mv-results-foot">
          <a className={cx('pill', { accent: !sprint || added })} href="#notebook">
            Open your notebook
          </a>
          <span className="an-meta">Saved answers wait under their skill.</span>
        </div>
      </section>
    </main>
  )
}

/* =====================================================================================
   Live rooms on the backend: rapid fire (C36, C37), the GATE draft mock and the Quant online test (T264)
   ===================================================================================== */

type Reply = number | number[] | string | undefined

/** One answer control for a live question: option rows for a pick (radio) or pick-several (checkbox), a typed number. */
function AnswerField({ id, format, options, value, onChange, disabled, onEnter }: { id: string; format: string; options: string[]; value: Reply; onChange: (v: Reply) => void; disabled?: boolean; onEnter?: () => void }) {
  if (format === 'numeric' || format === 'nat') {
    return (
      <div className="mv-type">
        <input
          className="ui-input"
          inputMode="decimal"
          autoComplete="off"
          aria-labelledby={id}
          placeholder="Type a number"
          disabled={disabled}
          value={typeof value === 'string' ? value : ''}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && onEnter?.()}
          onBlur={() => onEnter?.()}
        />
      </div>
    )
  }
  const many = format === 'msq'
  const picked = (i: number) => (many ? Array.isArray(value) && value.includes(i) : value === i)
  const toggle = (i: number) => {
    if (!many) return onChange(i)
    const now = Array.isArray(value) ? value : []
    const next = now.includes(i) ? now.filter((x) => x !== i) : [...now, i].sort()
    onChange(next.length ? next : undefined)
  }
  return (
    <div className="mv-opts-grid" role={many ? 'group' : 'radiogroup'} aria-labelledby={id}>
      {options.map((o, i) => (
        <button key={`${i}-${o}`} type="button" role={many ? 'checkbox' : 'radio'} aria-checked={picked(i)} disabled={disabled} className="mv-opt" onClick={() => toggle(i)}>
          <span className="mv-opt-key" aria-hidden="true">
            {'ABCDEFGH'[i]}
          </span>
          {o}
        </button>
      ))}
    </div>
  )
}

const answered = (v: Reply) => (typeof v === 'string' ? v.trim() !== '' : Array.isArray(v) ? v.length > 0 : v != null)

/** Rapid fire (#arena/rapid): 3 to 8 live questions, one at a time, graded on the server; the last answer sets the plan. */
function RapidRoom() {
  const [step, setStep] = useState<RapidStep | null>(null)
  const [loadErr, setLoadErr] = useState<string | null>(null)
  const [pick, setPick] = useState<Reply>(undefined)
  const [verdict, setVerdict] = useState<RapidVerdict | null>(null)
  const [sending, setSending] = useState(false)
  const [failed, setFailed] = useState<string | null>(null)
  const [log, setLog] = useState<boolean[]>([])
  const t0 = useRef(Date.now())

  async function load() {
    setLoadErr(null)
    setVerdict(null)
    setPick(undefined)
    setFailed(null)
    try {
      setStep(toRapidStep(await rapidNext()))
      t0.current = Date.now()
    } catch (e) {
      // No sample here: a sample question would have nothing to post to (never post a pick on a sample).
      setLoadErr(writeError(e).replace(/^Not saved/, 'No question'))
    }
  }
  useEffect(() => {
    load()
  }, [])

  async function send(dontKnow: boolean) {
    const q = step?.q
    if (!q || sending) return
    setSending(true)
    setFailed(null)
    try {
      const v = await answerRapid(q, dontKnow ? null : (pick as number | number[] | string), { dontKnow, seconds: (Date.now() - t0.current) / 1000 })
      setVerdict(v)
      setLog((l) => [...l, v.correct])
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        toast('That question had moved on. Here is the current one.')
        await load()
      } else setFailed(writeError(e))
    } finally {
      setSending(false)
    }
  }

  const q = step?.q
  const bar = (
    <RoomBar leave="Arena">
      <span className="an-chip">Rapid fire</span>
      {step && <span className="an-meta">{step.progress.asked} asked, {step.progress.min} to {step.progress.max}</span>}
    </RoomBar>
  )
  if (loadErr) {
    return (
      <main className="mv-room mv-practice">
        {bar}
        <section className="mv-brief an-raised" aria-label="Rapid fire">
          <h1>Rapid fire needs Funda’s server</h1>
          <p className="mv-verdict is-wrong" role="alert">{loadErr}</p>
          <button type="button" className="pill go accent" onClick={load}>
            Try again
          </button>
        </section>
      </main>
    )
  }
  if (!step) {
    return (
      <main className="mv-room mv-practice">
        {bar}
        <section className="mv-brief an-raised" aria-label="Rapid fire">
          <span className="ui-status" data-state="working">Getting your first question</span>
        </section>
      </main>
    )
  }
  if (step.done || (verdict?.done && !q)) {
    const week = verdict?.week_one ?? step.weekOne
    const right = log.filter(Boolean).length
    return (
      <main className="mv-room mv-practice">
        {bar}
        <section className="mv-brief an-raised" aria-label="Rapid fire done">
          <h1>{log.length ? `${right} of ${log.length} right` : 'Your rapid-fire round is done'}</h1>
          {log.length > 0 && (
            <div className="mv-done-dots" aria-hidden="true">
              {log.map((ok, i) => (
                <i key={i} className={ok ? 'is-clean' : 'is-miss'} />
              ))}
            </div>
          )}
          <p className="mv-brief-plux">
            <MascotIcon size={22} className="an-plux" />{' '}
            {week?.tested_items ? `${week.tested_items} answers went into your starting levels${week.replanned ? ', and your plan moved to match.' : '.'}` : 'It runs once, to set where you start. Practice and mocks take it from here.'}
          </p>
          <a className="pill go accent" href="#arena">
            Back to Arena
          </a>
        </section>
      </main>
    )
  }
  if (!q) {
    // the server sent a question this room can't show (no text, or a pick with no options): the round isn't over
    return (
      <main className="mv-room mv-practice">
        {bar}
        <section className="mv-brief an-raised" aria-label="Rapid fire">
          <h1>This question didn’t come through</h1>
          <p className="mv-verdict is-wrong" role="alert">
            Funda sent a question this room can’t show. Your round isn’t over. Try again to ask for it once more.
          </p>
          <button type="button" className="pill go accent" onClick={load}>
            Try again
          </button>
        </section>
      </main>
    )
  }
  const ok = verdict?.correct
  return (
    <main className="mv-room mv-practice">
      {bar}
      <section className="mv-prac">
        <article key={q.item_id} className="mv-q an-raised" aria-labelledby="rf-q">
          <div className="mv-q-top">
            <span className="mv-q-skill">{q.topic}</span>
            {q.source && <span className="an-chip">{q.source}</span>}
          </div>
          <h2 id="rf-q" style={{ whiteSpace: 'pre-line' }}>{q.text}</h2>
          <AnswerField id="rf-q" format={q.format} options={q.options} value={pick} onChange={setPick} disabled={!!verdict || sending} />
          {verdict && (
            <p className={cx('mv-verdict', ok ? 'is-right' : 'is-wrong')} role="status">
              <b>{ok ? 'Right.' : verdict.dont_know ? 'Fair enough.' : 'Not quite.'}</b> {verdict.answer ? `The answer: ${verdict.answer}.` : ''}
            </p>
          )}
          {failed && (
            <p className="mv-verdict is-wrong" role="alert">
              {failed}
            </p>
          )}
          <div className="mv-q-foot is-in">
            {verdict ? (
              <button type="button" className="pill accent" onClick={() => (verdict.done ? setStep({ ...step, done: true, q: null }) : load())}>
                {verdict.done ? 'See how it went' : 'Next question'}
              </button>
            ) : (
              <>
                <button type="button" className="pill ghosted" disabled={sending} onClick={() => send(true)}>
                  Don’t know
                </button>
                <button type="button" className="pill accent" disabled={sending || !answered(pick)} onClick={() => send(false)}>
                  {sending ? 'Checking…' : 'Check'}
                </button>
              </>
            )}
          </div>
        </article>
      </section>
    </main>
  )
}

/** A form list for the GATE and Quant rooms: what the server offers, or why it offers nothing. */
function FormList({ title, forms, err, href, note }: { title: string; forms: Array<{ id: string; name: string; meta: string; off?: string }> | null; err: string | null; href: string; note: string }) {
  return (
    <main className="mv-room mv-mock">
      <RoomBar />
      <section className="mv-brief an-raised" aria-label={title}>
        <h1>{title}</h1>
        {err ? (
          <p className="mv-verdict is-wrong" role="alert">
            <b>Not available here.</b> {err}
          </p>
        ) : !forms ? (
          <span className="ui-status" data-state="working">Loading the forms</span>
        ) : (
          <div className="mv-saves">
            {forms.map((f) => (
              <div key={f.id} className="mv-save">
                <div className="mv-save-tags">
                  <span className="an-chip">{f.meta}</span>
                  {f.off && <span className="an-chip is-warn">{f.off}</span>}
                </div>
                <p className="mv-save-why">
                  <b>{f.name}</b>
                </p>
                {!f.off && (
                  <a className="pill small" href={`#${href}/${f.id}`}>
                    Open
                  </a>
                )}
              </div>
            ))}
          </div>
        )}
        <p className="mv-brief-plux">
          <MascotIcon size={22} className="an-plux" /> {note}
        </p>
      </section>
    </main>
  )
}

/** GATE draft mock (#arena/gate/<form>): every answer saved as it's given, the clock on the server, then submit. */
function GateRoom({ form }: { form?: string }) {
  const [list, setList] = useState<GateForm[] | null>(null)
  const [st, setSt] = useState<GateState | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [failed, setFailed] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [at, setAt] = useState(0)
  const [drafts, setDrafts] = useState<Record<number, Reply>>({})
  useEffect(() => {
    const load = form ? gateRead(form).then(setSt) : gateForms().then(setList)
    load.catch((e) => setErr(writeError(e).replace(/^Not saved \(error \d+\)\. ?/, '')))
  }, [form])
  const left = useCountdown(Math.round(st?.remaining_s ?? 0), st?.status === 'in_progress')
  // the server's clock ran out: read the attempt again (the server closes and marks it), so no save 409s on a dead attempt
  const ticking = useRef(false)
  useEffect(() => {
    if (st?.status !== 'in_progress' || !form) return
    if (left > 0) ticking.current = true
    else if (ticking.current) {
      ticking.current = false
      gateRead(form).then(setSt, (e) => setFailed(writeError(e)))
    }
  }, [left, st?.status, form])

  if (!form || err || !st) {
    if (form && !err) return <FormList title="GATE mock" forms={null} err={null} href="arena/gate" note="" />
    return <FormList title="GATE mock" forms={list?.map((f) => ({ id: f.id, name: f.name, meta: `${Math.round(f.duration_s / 60)} min · ${f.max_marks} marks` })) ?? null} err={err} href="arena/gate" note="Draft papers in the GATE format. Every answer saves as you go." />
  }
  async function run(write: () => Promise<GateState>) {
    if (busy) return false
    setBusy(true)
    setFailed(null)
    try {
      setSt(await write())
      return true
    } catch (e) {
      setFailed(writeError(e))
      return false
    } finally {
      setBusy(false)
    }
  }
  if (st.status === 'ready') {
    return (
      <main className="mv-room mv-mock">
        <RoomBar />
        <section className="mv-brief an-raised" aria-label="Before you start">
          <h1>{st.name}</h1>
          <ul className="mv-rules">
            {st.sections.map((s) => (
              <li key={s.name}>
                <b>{s.questions}</b> {s.name}, {s.marks} marks
              </li>
            ))}
            <li>
              <b>{Math.round(st.duration_s / 60)}</b> minutes
            </li>
          </ul>
          {failed && <p className="mv-verdict is-wrong" role="alert">{failed}</p>}
          <button type="button" className="pill go accent" disabled={busy} onClick={() => run(() => gateStart(form))}>
            Start · {Math.round(st.duration_s / 60)} min <span aria-hidden="true">→</span>
          </button>
        </section>
      </main>
    )
  }
  if (st.status === 'complete' && st.result) {
    const r = st.result
    return (
      <main className="mv-room mv-mock is-results">
        <RoomBar leave="Arena" />
        <section className="mv-score an-raised" aria-label="Your result">
          <div className="mv-score-num">
            <b>{marksText(r.marks)}</b>
            <span>of {r.max_marks}</span>
          </div>
          <div className="mv-score-copy">
            <h1>
              {r.correct} right, {r.wrong} wrong, {r.unanswered} left blank
            </h1>
            <div className="mv-score-strip" aria-label="Each section">
              {r.sections.map((s) => (
                <span key={s.name} className="mv-strip-q">
                  <b>{marksText(s.marks)}</b> of {s.max_marks} · {s.name}
                </span>
              ))}
            </div>
          </div>
        </section>
      </main>
    )
  }
  const qs = st.questions ?? []
  const q = qs[at]
  if (!q) return null
  const saved = st.responses ?? {}
  const value: Reply = q.position in drafts ? drafts[q.position] : (saved[String(q.position)] as Reply)
  /** Save one answer. The screen shows it as saved only after the server says so. */
  const save = async (v: Reply) => {
    const pos = q.position
    const drop = (d: Record<number, Reply>) => {
      const { [pos]: _, ...rest } = d
      return rest
    }
    // the same value the server already holds: nothing to send, and the draft goes so "Saved" shows again
    if (q.format === 'nat' && v === saved[String(pos)]) return setDrafts(drop)
    setDrafts((d) => ({ ...d, [pos]: v }))
    const ok = await run(() => gateSave(form, st.attempt_id!, pos, answered(v) ? (v as number | number[] | string) : null))
    // only drop the draft this save sent: "12" typed while "1" was saving stays a draft
    if (ok) setDrafts((d) => (d[pos] === v ? drop(d) : d))
  }
  return (
    <main className="mv-room mv-mock">
      <RoomBar leave="Leave">
        <Timer left={left} total={st.duration_s} />
      </RoomBar>
      <section className="mv-q-wrap">
        <nav className="mv-q-nav" aria-label="Questions">
          {qs.map((x, i) => (
            <button key={x.position} type="button" className={cx('mv-q-pip', { on: i === at, done: String(x.position) in saved })} aria-current={i === at ? 'step' : undefined} aria-label={`Question ${x.position}${String(x.position) in saved ? ', saved' : ''}`} onClick={() => setAt(i)}>
              {x.position}
            </button>
          ))}
        </nav>
        <article key={q.position} className="mv-q an-raised" aria-labelledby={`g-${q.position}`}>
          <div className="mv-q-top">
            <span className="an-meta">
              {q.section} · {q.marks} {q.marks === 1 ? 'mark' : 'marks'}
            </span>
            {String(q.position) in saved && !(q.position in drafts) && <span className="ui-status" data-state="done">Saved</span>}
          </div>
          <h2 id={`g-${q.position}`} style={{ whiteSpace: 'pre-line' }}>{q.text}</h2>
          <AnswerField
            id={`g-${q.position}`}
            format={q.format}
            options={q.options ?? []}
            value={value}
            disabled={busy && q.format !== 'nat'}
            onChange={(v) => (q.format === 'nat' ? setDrafts((d) => ({ ...d, [q.position]: v })) : save(v))}
            onEnter={() => q.position in drafts && save(drafts[q.position])}
          />
        </article>
        {failed && <p className="mv-verdict is-wrong" role="alert">{failed}</p>}
        <footer className="mv-q-foot">
          <button type="button" className="pill ghosted" disabled={at === 0} onClick={() => setAt((a) => a - 1)}>
            Back
          </button>
          <span className="an-meta">
            {Object.keys(saved).length} of {qs.length} saved
          </span>
          {at === qs.length - 1 ? (
            <button type="button" className="pill accent" disabled={busy} onClick={() => run(() => gateSubmit(form, st.attempt_id!))}>
              Submit
            </button>
          ) : (
            <button type="button" className="pill accent" onClick={() => setAt((a) => a + 1)}>
              Next
            </button>
          )}
        </footer>
      </section>
    </main>
  )
}

/** Quant online test (#arena/quant/<form>): one step at a time on the server's clock, then the market-making game. */
function QuantRoom({ form }: { form?: string }) {
  const [list, setList] = useState<QuantState[] | null>(null)
  const [st, setSt] = useState<QuantState | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [failed, setFailed] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [pick, setPick] = useState<Reply>(undefined)
  const [quote, setQuote] = useState({ bid: '', ask: '', size: '1' })
  const reload = () => (form ? quantRead(form).then(setSt) : quantForms().then(setList))
  useEffect(() => {
    reload().catch((e) => setErr(writeError(e).replace(/^Not saved \(error \d+\)\. ?/, '')))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form])
  const left = useCountdown(Math.round(st?.remaining_s ?? 0), st?.status === 'question')

  if (!form || err || !st) {
    if (form && !err) return <FormList title="Quant online test" forms={null} err={null} href="arena/quant" note="" />
    return (
      <FormList
        title="Quant online test"
        forms={list?.map((f, i) => ({ id: f.id ?? String(i + 1), name: f.name, meta: f.sections.map((s) => s.name).join(' · '), off: quantPlayable(f) ? undefined : 'Not enough checked questions yet' })) ?? null}
        err={err}
        href="arena/quant"
        note="The reported test format: timed sections, then a market-making game."
      />
    )
  }
  async function act(write: () => Promise<QuantState>) {
    if (busy) return
    setBusy(true)
    setFailed(null)
    try {
      setSt(await write())
      setPick(undefined)
    } catch (e) {
      setFailed(writeError(e))
      if (e instanceof ApiError && e.status === 409) await reload().catch(() => undefined) // it moved on: show the current step
    } finally {
      setBusy(false)
    }
  }
  const step = st.step ?? 0
  const head = (
    <RoomBar leave="Leave">
      {st.status === 'question' && <Timer left={left} total={Math.max(1, Math.round(st.sections[st.section ?? 0]?.time_limit_s ?? st.remaining_s ?? 1))} />}
    </RoomBar>
  )
  if (st.status === 'ready') {
    return (
      <main className="mv-room mv-mock">
        <RoomBar />
        <section className="mv-brief an-raised" aria-label="Before you start">
          <h1>{st.name}</h1>
          <ul className="mv-rules">
            {st.sections.map((s) => (
              <li key={s.name}>
                <b>{s.turns ?? s.questions}</b> {s.name}
                {s.time_limit_s ? `, ${Math.round(s.time_limit_s / 60)} min` : ''}
              </li>
            ))}
          </ul>
          {failed && <p className="mv-verdict is-wrong" role="alert">{failed}</p>}
          <button type="button" className="pill go accent" disabled={busy} onClick={() => act(() => quantStart(form))}>
            Start <span aria-hidden="true">→</span>
          </button>
        </section>
      </main>
    )
  }
  if (st.status === 'short_slots') {
    const n = st.short_slots?.length ?? 0
    return (
      <main className="mv-room mv-mock">
        <RoomBar />
        <section className="mv-brief an-raised" aria-label={st.name}>
          <h1>{st.name}</h1>
          <p className="mv-verdict is-wrong" role="status">
            <b>Not ready to take yet.</b> {n ? `${n} ${n === 1 ? 'question slot has' : 'question slots have'} no checked question yet.` : 'Some question slots have no checked question yet.'}
          </p>
          <a className="pill go accent" href="#arena/quant">
            Back to the forms
          </a>
        </section>
      </main>
    )
  }
  if (st.status === 'complete') {
    return (
      <main className="mv-room mv-mock is-results">
        <RoomBar leave="Arena" />
        <section className="mv-score an-raised" aria-label="Your result">
          <div className="mv-score-copy">
            <h1>{st.name}: done</h1>
            <div className="mv-score-strip" aria-label="Each section">
              {(st.objective_scores ?? []).map((s) => (
                <span key={s.name} className="mv-strip-q">
                  <b>{s.points}</b> of {s.max_points} · {s.name} ({s.right} right, {s.wrong} wrong, {s.skipped} skipped)
                </span>
              ))}
              {st.market_score &&
                Object.entries(st.market_score).map(([k, v]) => (
                  <span key={k} className="mv-strip-q">
                    <b>{typeof v === 'object' ? JSON.stringify(v) : String(v)}</b> {k.replace(/_/g, ' ')}
                  </span>
                ))}
            </div>
          </div>
        </section>
      </main>
    )
  }
  if (st.status === 'market' && st.market) {
    const mk = st.market
    const n = (s: string) => (/^-?\d+$/.test(s.trim()) ? Number(s) : NaN)
    const ready = [quote.bid, quote.ask, quote.size].every((s) => Number.isFinite(n(s))) && n(quote.bid) < n(quote.ask) && n(quote.size) > 0
    return (
      <main className="mv-room mv-mock">
        {head}
        <section className="mv-q-wrap">
          <article className="mv-q an-raised" aria-labelledby="qm-h">
            <div className="mv-q-top">
              <span className="an-meta">
                Turn {mk.turn} of {mk.turns} · holding {mk.inventory} (limit {mk.inventory_limit}) · tick {mk.tick_size}
              </span>
            </div>
            <h2 id="qm-h">Quote a bid and an ask</h2>
            {(['bid', 'ask', 'size'] as const).map((k) => (
              <div key={k} className="mv-type">
                <input className="ui-input" inputMode="numeric" autoComplete="off" aria-label={k === 'size' ? 'Size' : k === 'bid' ? 'Bid' : 'Ask'} placeholder={k === 'size' ? 'Size' : k === 'bid' ? `Bid, e.g. ${mk.example_quote?.bid ?? 98}` : `Ask, e.g. ${mk.example_quote?.ask ?? 102}`} value={quote[k]} onChange={(e) => setQuote((x) => ({ ...x, [k]: e.target.value }))} />
              </div>
            ))}
            {mk.last_fills.length > 0 && <p className="an-meta">{mk.last_fills.length} fills last turn</p>}
          </article>
          {failed && <p className="mv-verdict is-wrong" role="alert">{failed}</p>}
          <footer className="mv-q-foot">
            <span className="an-meta">The bid must be below the ask</span>
            <button type="button" className="pill accent" disabled={busy || !ready} onClick={() => act(() => quantAct(form, { type: 'quote', step, bid: n(quote.bid), ask: n(quote.ask), size: n(quote.size) }))}>
              Quote
            </button>
          </footer>
        </section>
      </main>
    )
  }
  const q = st.question
  if (!q) return null
  const response = (): number | string | null => (typeof pick === 'number' ? pick : typeof pick === 'string' && pick.trim() ? pick.trim() : null)
  return (
    <main className="mv-room mv-mock">
      {head}
      <section className="mv-q-wrap">
        <article key={step} className="mv-q an-raised" aria-labelledby="qq-h">
          <div className="mv-q-top">
            <span className="an-meta">
              {st.sections[st.section ?? 0]?.name} · question {st.position}
            </span>
          </div>
          <h2 id="qq-h" style={{ whiteSpace: 'pre-line' }}>{q.text}</h2>
          <AnswerField id="qq-h" format={q.format === 'mcq' ? 'mcq' : 'numeric'} options={q.options ?? []} value={pick} onChange={setPick} disabled={busy} />
        </article>
        {failed && <p className="mv-verdict is-wrong" role="alert">{failed}</p>}
        <footer className="mv-q-foot">
          <button type="button" className="pill ghosted" disabled={busy} onClick={() => act(() => quantAct(form, { type: 'answer', step, response: null }))}>
            Skip
          </button>
          <span className="an-meta">No going back</span>
          <button type="button" className="pill accent" disabled={busy || !answered(pick)} onClick={() => act(() => quantAct(form, { type: 'answer', step, response: response() }))}>
            Answer
          </button>
        </footer>
      </section>
    </main>
  )
}

/** "The key length only" reads mid-sentence as "the key length only"; an acronym or O(n) keeps its case. */
const lower = (s: string) => (/^[A-Z][a-z]/.test(s) ? s[0]!.toLowerCase() + s.slice(1) : s)
/** The sprint after a weak mock is a proposed change, so it waits for a yes on Today like any other (PRN-03). */
function proposeSprint(skill: string, days: number) {
  add({ tier: 2, title: `${skill} sprint, ${days} days`, why: `Your OA mock missed ${skill}. A short sprint before ${OA.window} fixes it.`, source: 'Your OA mock, marked by code', state: 'proposed', href: '#arena' })
}


/* =====================================================================================
   Interview or role play (M5, M6): step-out → live → grading → report
   ===================================================================================== */

const wordsOf = (s: string) => s.split(' ')

function TalkRoom({ id }: { id: string }) {
  useTrack(mvpDials)
  const room = roomById(id)!
  const { script: SCRIPT, criteria, topic } = sessionOf(id)
  const sub = location.hash.split('/')[3]
  const [phase, setPhase] = useState<'ready' | 'live' | 'grading' | 'report'>(sub === 'report' ? 'report' : 'ready')
  const [turns, setTurns] = useState<Turn[]>(() => (sub === 'report' ? fullTranscript(SCRIPT) : []))
  const [talk, setTalk] = useState<TalkState>('idle')
  const [mode, setMode] = useState<'voice' | 'text'>('voice')
  const [draft, setDraft] = useState('')
  const [step, setStep] = useState(0)
  const [gradeAt, setGradeAt] = useState(0)
  const left = useCountdown(room.mins * 60, phase === 'live')
  const timers = useRef<number[]>([])
  const live = useRef({ talk, step, t0: 0 })
  live.current.talk = talk
  live.current.step = step
  const after = (ms: number, f: () => void) => timers.current.push(window.setTimeout(f, ms))
  const every = (ms: number, f: () => void) => {
    const t = window.setInterval(f, ms)
    timers.current.push(t)
    return t
  }
  const stopAll = () => {
    timers.current.forEach((t) => (window.clearTimeout(t), window.clearInterval(t)))
    timers.current = []
  }
  useEffect(() => stopAll, [])
  const stamp = () => clock((Date.now() - live.current.t0) / 1000)

  /** The interviewer's line lands word by word, as speech would; the student can cut in. */
  function speak(n: number) {
    const line = SCRIPT[n]!.them
    const words = wordsOf(line)
    let k = 0
    setTalk('speaking')
    setTurns((ts) => [...ts, { who: 'them', text: '', at: stamp(), partial: true }])
    const t = every(150, () => {
      k++
      setTurns((ts) => ts.map((x, i) => (i === ts.length - 1 ? { ...x, text: words.slice(0, k).join(' '), partial: k < words.length } : x)))
      if (k >= words.length) {
        window.clearInterval(t)
        setTalk('idle')
        if (n === SCRIPT.length - 1) after(1200, grade)
      }
    })
  }
  function begin() {
    live.current.t0 = Date.now()
    setPhase('live')
    after(500, () => speak(0))
  }
  /** Hold to talk: the sample answer streams in while held (a stand-in for on-device speech to text). */
  function press(down: boolean) {
    const s = live.current.talk
    if (down) {
      if (s === 'thinking' || phase !== 'live' || !SCRIPT[live.current.step]?.you) return
      if (s === 'speaking') {
        /* VOX-03: cutting in stops its audio and keeps only what was heard */
        stopAll()
        setTurns((ts) => ts.map((x, i) => (i === ts.length - 1 ? { ...x, partial: false, cut: true } : x)))
      }
      const words = wordsOf(SCRIPT[live.current.step]!.you)
      let k = 0
      setTalk('listening')
      setTurns((ts) => [...ts, { who: 'you', text: '', at: stamp(), partial: true }])
      const t = every(170, () => {
        k = Math.min(words.length, k + 1)
        setTurns((ts) => ts.map((x, i) => (i === ts.length - 1 ? { ...x, text: words.slice(0, k).join(' ') } : x)))
        if (k >= words.length) window.clearInterval(t)
      })
      return
    }
    if (s !== 'listening') return
    stopAll()
    /* On release the final transcript lands whole. */
    reply(SCRIPT[live.current.step]!.you)
  }
  function reply(text: string) {
    setTurns((ts) => {
      const last = ts[ts.length - 1]
      const mine = { who: 'you' as const, text, at: last?.who === 'you' ? last.at : stamp() }
      return last?.who === 'you' && last.partial ? [...ts.slice(0, -1), mine] : [...ts, mine]
    })
    const n = live.current.step + 1
    setStep(n)
    setTalk('thinking')
    /* The reflex lane fills the wait with a line that's true whatever was said. */
    after(450, () => setTurns((ts) => [...ts, { who: 'them', text: REFLEX[n % REFLEX.length]!, at: stamp(), reflex: true }]))
    after(1300, () => speak(n))
  }
  function grade() {
    stopAll()
    setPhase('grading')
    setTalk('idle')
    let k = 0
    const t = every(650, () => {
      k++
      setGradeAt(k)
      if (k >= GRADING_STEPS.length) {
        window.clearInterval(t)
        addResult({ room: id, title: `${room.role.title}: ${topic}`, state: 'done', agreed: 'Graded 3 times', level: 3 })
        after(500, () => setPhase('report'))
      }
    })
  }

  /* Space holds to talk anywhere in the room, except while typing. */
  useEffect(() => {
    if (phase !== 'live' || mode !== 'voice') return
    const typing = (e: KeyboardEvent) => e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement || (e.target as HTMLElement)?.closest?.('button')
    const down = (e: KeyboardEvent) => {
      if (e.key !== ' ' || e.repeat || typing(e)) return
      e.preventDefault()
      press(true)
    }
    const up = (e: KeyboardEvent) => {
      if (e.key !== ' ' || typing(e)) return
      e.preventDefault()
      press(false)
    }
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
    }
  })

  /* Follow the newest line until the student scrolls up to reread; name what came while they were away. */
  const tail = useFollowEnd<HTMLDivElement>(turns)

  if (phase === 'ready') {
    return (
      <main className="mv-room mv-talk">
        <RoomBar />
        <div className="mv-ready">
          <div className="mv-ready-role">
            <span className={cx('an-role', room.role.kind && `is-${room.role.kind}`)} aria-hidden="true">
              {room.role.glyph}
            </span>
            <div>
              <h1>{room.role.title}</h1>
              <p className="an-meta">{room.role.who}</p>
            </div>
          </div>
          <p className="mv-ready-brief">{room.brief}</p>
          <div className="mv-next-chips">
            {room.chips.map((c) => (
              <span key={c} className="an-chip">
                {c}
              </span>
            ))}
            <span className="an-chip is-cap">Practice score, capped</span>
          </div>
          <Character state="step-out" role={room.role} mins={room.mins} as={room.as?.[0]} onReady={begin} />
          <p className="an-meta mv-ready-note">
            <Mic /> Hold the key or <kbd className="ui-kbd">Space</kbd> to talk. You can type instead at any point.
          </p>
        </div>
      </main>
    )
  }

  if (phase === 'grading') {
    return (
      <main className="mv-room mv-talk">
        <RoomBar leave="Arena" />
        <div className="mv-grading">
          <StepLoader steps={GRADING_STEPS} at={Math.min(gradeAt, GRADING_STEPS.length - 1)} state={gradeAt >= GRADING_STEPS.length ? 'done' : 'working'} />
          <p className="an-meta">Three gradings, and a score counts only where they agree.</p>
        </div>
      </main>
    )
  }

  if (phase === 'report') {
    return (
      <main className="mv-room mv-talk is-report">
        <RoomBar leave="Arena" />
        <div className="mv-report">
          <Character state="back" role={room.role} />
          <RubricReport title={`${room.role.title}: ${topic}`} criteria={criteria} onPractise={() => {
              /* Another round, from the top: the same room is where trade-offs get practised. */
              setTurns([])
              setStep(0)
              setGradeAt(0)
              setPhase('ready')
              if (location.hash.endsWith('/report')) history.replaceState(null, '', `#arena/room/${id}`)
              window.scrollTo(0, 0)
            }} />
          <details className="mv-fold">
            <summary>
              Transcript · {turns.filter((t) => !t.reflex).length} turns
            </summary>
            <Transcript turns={turns.filter((t) => !t.reflex)} them={room.role.title} />
          </details>
        </div>
      </main>
    )
  }

  const used = turns.filter((t) => t.who === 'you' && !t.partial).length
  const ended = step >= SCRIPT.length - 1 && talk === 'idle'
  return (
    <main className="mv-room mv-talk is-live">
      <RoomBar leave="Quit">
        <Character state="in" role={room.role} />
        <TurnCount used={used} cap={12} />
        <Timer left={left} total={room.mins * 60} />
      </RoomBar>
      <div className="mv-stage" ref={tail.ref}>
        <Transcript turns={turns} them={room.role.title} />
        <JumpRail show={tail.behind} words={`More from the ${room.role.title.toLowerCase()}`} onJump={tail.jump} />
      </div>
      {/* Plux's voice orb (src/agent/VoiceRoom): the same four moods as Talk, its face kept Focused in a room (MOOD-05). */}
      <footer className="mv-talkbar" data-voiceroom-slot>
        {mode === 'voice' && <VoiceOrb size={mvpDials.arenaOrbSize} look={mvpDials.orbLook} mood={talk === 'idle' ? (used > 0 && turns[turns.length - 1]?.cut ? 'interrupted' : 'ready') : talk === 'failed' ? 'failed' : talk === 'interrupted' ? 'interrupted' : talk} />}
        {mode === 'voice' ? (
          <TalkControl mode="push" them={room.as?.[1]} state={talk === 'idle' && used > 0 && turns[turns.length - 1]?.cut ? 'interrupted' : talk} onPress={press} />
        ) : (
          <form
            className="mv-type an-raised"
            onSubmit={(e) => {
              e.preventDefault()
              if (!draft.trim() || talk !== 'idle' || ended) return
              reply(draft.trim())
              setDraft('')
            }}
          >
            <label className="mv-sr" htmlFor="mv-type">
              Your answer
            </label>
            <input id="mv-type" className="ui-input" value={draft} onChange={(e) => setDraft(e.target.value)} placeholder={talk === 'idle' ? 'Type your answer' : 'Wait for the question'} autoComplete="off" />
            <button type="submit" className="pill small accent" disabled={!draft.trim() || talk !== 'idle' || ended}>
              Send
            </button>
          </form>
        )}
        <div className="mv-talkbar-side">
          <button type="button" className="pill small ghosted" onClick={() => setMode((m) => (m === 'voice' ? 'text' : 'voice'))}>
            {mode === 'voice' ? (
              <>
                <Keys /> Type instead
              </>
            ) : (
              <>
                <Mic /> Talk instead
              </>
            )}
          </button>
          <button type="button" className="pill small" onClick={grade} disabled={used === 0}>
            End and grade
          </button>
        </div>
      </footer>
    </main>
  )
}

/** For opening a past report directly: the whole script, as it went. */
function fullTranscript(SCRIPT: Exchange[]): Turn[] {
  const out: Turn[] = []
  SCRIPT.forEach((x, i) => {
    out.push({ who: 'them', text: x.them, at: clock(i * 70 + 4) })
    if (x.you) out.push({ who: 'you', text: x.you, at: clock(i * 70 + 30) })
  })
  return out
}

/* =====================================================================================
   Practice with hints (R-034, R-130): free hints, three rungs, the source on every question
   ===================================================================================== */

function PracticeRoom({ room }: { room: string }) {
  // T279 row 14: the desk is the server's (GET /arena/practice/{room}); a room it doesn't have, or the server down, plays
  // the sample PRACTICE set, which posts nothing.
  const [src, setSrc] = useState<{ qs: PracticeQ[]; live: boolean; loop?: LoopDeskInfo } | null>(null)
  useEffect(() => {
    let alive = true
    // The core loop's desk first (one question at a time); the server says no (409) under P1_PRACTISE=blocks, and
    // any other miss plays the fixed desk, as before.
    fetchLoopDesk(room)
      .catch(() => null)
      .then((loop) => {
        if (loop?.loop) return void (alive && setSrc({ qs: [], live: true, loop }))
        return liveOr(() => fetchDesk(room), null, 'arena practice').then(({ data, live }) => {
          if (!alive) return
          const qs = live ? deskQuestions(data?.questions) : []
          setSrc(qs.length ? { qs, live: true } : { qs: PRACTICE, live: false })
        })
      })
    return () => {
      alive = false
    }
  }, [room])
  if (!src)
    return (
      <main className="mv-room mv-practice">
        <RoomBar leave="Arena" />
        <StepLoader steps={[{ label: 'Getting your questions', secs: 1 }]} at={0} />
      </main>
    )
  if (src.loop) return <LoopDesk room={room} desk={src.loop} />
  return <PracticeDesk room={room} qs={src.qs} live={src.live} />
}

/** Seconds on the question itself: the tab being hidden or the window away from it does not count. */
function useActiveSeconds(resetKey: unknown) {
  const acc = useRef(0)
  const since = useRef<number | null>(null)
  useEffect(() => {
    const on = () => document.visibilityState === 'visible' && document.hasFocus()
    const start = () => { if (since.current == null && on()) since.current = Date.now() }
    const stop = () => { if (since.current != null) acc.current += Date.now() - since.current; since.current = null }
    const sync = () => (on() ? start() : stop())
    acc.current = 0
    since.current = null
    sync()
    document.addEventListener('visibilitychange', sync)
    window.addEventListener('focus', sync)
    window.addEventListener('blur', sync)
    return () => {
      document.removeEventListener('visibilitychange', sync)
      window.removeEventListener('focus', sync)
      window.removeEventListener('blur', sync)
    }
  }, [resetKey])
  return () => (acc.current + (since.current != null ? Date.now() - since.current : 0)) / 1000
}

/**
 * The practice desk on the core loop: ask for the next question, show it, hints on request (a nudge, then a worked
 * step), one answer, the result, the next. The loop picks each question after the one before it, says what kind it is
 * (practice, a check to confirm the topic, a review), lets a wrong first try go once more, and takes "Show me" as
 * giving up. The desk's look is the fixed desk's.
 */
function LoopDesk({ room, desk }: { room: string; desk: LoopDeskInfo }) {
  const [q, setQ] = useState<LoopAsk | null>(null)
  const [pick, setPick] = useState<number | null>(null)
  const [rung, setRung] = useState(0)
  const [texts, setTexts] = useState<Record<number, string>>({})
  const [tried, setTried] = useState<number[]>([])
  const [res, setRes] = useState<LoopResult | null>(null)
  const [log, setLog] = useState<{ ok: boolean; hints: number; shown: boolean }[]>([])
  const [attempts, setAttempts] = useState<string[]>([])
  const [solo, setSolo] = useState<{ alone: number; tried: number } | null>(null)
  const [state, setState] = useState<'asking' | 'ready' | 'empty' | 'done'>('asking')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const seconds = useActiveSeconds(q?.attempt_id)
  const confirmish = q?.mode === 'confirm' || q?.mode === 'review_confirm'

  async function finish(all: string[]) {
    setBusy(true)
    setErr(null)
    try {
      const d = await loopFinish(room, all)
      setSolo(d.solo)
      setState('done')
    } catch (e) {
      setErr(deskError(e, 'saved'))
    } finally {
      setBusy(false)
    }
  }
  /** The next question: the topic the loop would ask on (due reviews first), or the next one when it has nothing here. */
  async function advance(all: string[], first?: string | null) {
    setBusy(true)
    setErr(null)
    try {
      let topic = first !== undefined ? first : (await fetchLoopDesk(room)).next_topic
      for (let hop = 0; topic && hop < desk.topics.length; hop++) {
        const ask = await loopNext(room, topic)
        if (ask.question) {
          setQ(ask)
          setPick(null)
          setRung(ask.hints)
          setTexts({})
          setTried([])
          setRes(null)
          setState('ready')
          return
        }
        const d = await fetchLoopDesk(room)
        if (!d.next_topic || d.next_topic === topic) break
        topic = d.next_topic
      }
      if (all.length) await finish(all)
      else setState('empty')
    } catch (e) {
      setErr(deskError(e, 'checked'))
    } finally {
      setBusy(false)
    }
  }
  useEffect(() => {
    void advance([], desk.next_topic)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [room])

  if (state === 'asking' && !q)
    return (
      <main className="mv-room mv-practice">
        <RoomBar leave="Arena" />
        {err ? (
          <section className="mv-brief an-raised">
            <h1>The desk didn’t open.</h1>
            <p className="mv-verdict is-wrong" role="alert">{err}</p>
            <button type="button" className="pill accent" onClick={() => void advance([], desk.next_topic)}>Try again</button>
          </section>
        ) : (
          <StepLoader steps={[{ label: 'Getting your first question', secs: 1 }]} at={0} />
        )}
      </main>
    )
  if (state === 'empty')
    return (
      <main className="mv-room mv-practice">
        <RoomBar leave="Arena" />
        <section className="mv-brief an-raised" aria-label="Nothing to ask">
          <h1>Nothing to ask on this desk right now.</h1>
          <p className="mv-brief-plux">
            <MascotIcon size={22} className="an-plux" /> The topics here are proven and none is due back yet. A review will come when it is due.
          </p>
          <a className="pill go accent" href="#arena">Back to Arena</a>
        </section>
      </main>
    )
  if (state === 'done') {
    const clean = log.filter((l) => l.ok && !l.hints).length
    return (
      <main className="mv-room mv-practice">
        <RoomBar leave="Arena" />
        <section className="mv-brief an-raised" aria-label="Practice done">
          <h1>{log.filter((l) => l.ok).length} of {log.length} right, {clean} with no hints</h1>
          <div className="mv-done-dots" aria-hidden="true">
            {log.map((l, i) => (
              <i key={i} className={cx(l.ok ? (l.hints ? 'is-hinted' : 'is-clean') : 'is-miss')} />
            ))}
          </div>
          <p className="mv-brief-plux">
            <MascotIcon size={22} className="an-plux" /> Hinted answers count as practice. The clean ones go toward proof.
          </p>
          {solo && <p className="an-meta">In your practice log: {solo.alone} of {solo.tried} alone, all time.</p>}
          <a className="pill go accent" href="#arena">Back to Arena</a>
        </section>
      </main>
    )
  }
  if (!q || !q.question || !q.attempt_id) return null
  const aid = q.attempt_id
  const qu = q.question
  const shown = !!res?.shown
  const right = res ? rightIndex(res.answer, qu.options) : -1
  const ok = res?.correct === true
  const retrying = !res && tried.length > 0

  async function check() {
    if (busy || pick == null) return
    setBusy(true)
    setErr(null)
    try {
      const r = await loopAnswer(aid, pick, seconds())
      if (r.retry) setTried((t) => [...t, pick])
      else {
        setRes(r)
        setLog((l) => [...l, { ok: r.correct === true && tried.length === 0, hints: rung, shown: false }])
        setAttempts((a) => [...a, aid])
      }
      setPick(null)
    } catch (e) {
      setErr(deskError(e, 'checked'))
    } finally {
      setBusy(false)
    }
  }
  async function reveal() {
    if (busy || res) return
    setBusy(true)
    setErr(null)
    try {
      const r = await loopAnswer(aid, null, seconds(), true)
      setRes(r)
      setRung(3)
      setLog((l) => [...l, { ok: false, hints: rung, shown: true }])
      setAttempts((a) => [...a, aid])
    } catch (e) {
      setErr(deskError(e, 'shown'))
    } finally {
      setBusy(false)
    }
  }
  function openRung(i: number) {
    if (busy || res) return
    if (i === 2) return void reveal()
    setErr(null)
    setRung(i + 1)
    setTexts((t) => ({ ...t, [i]: '…' }))
    loopHint(aid, (i + 1) as 1 | 2)
      .then((h) => setTexts((t) => ({ ...t, [i]: h.text ?? 'There is no hint stored for this one.' })))
      .catch(() => setTexts((t) => ({ ...t, [i]: 'The hint didn’t load. Try the next rung, or ask again later.' })))
  }
  function next() {
    if (busy) return
    if (log.length >= desk.n) void finish(attempts)
    else void advance(attempts)
  }
  const verdict = res
    ? shown
      ? 'Shown. It counts as one you gave up on.'
      : ok
        ? res.certified
          ? 'Right, and that proves this topic.'
          : tried.length
            ? 'Right on the second go.'
            : rung
              ? `Right, with ${rung === 1 ? 'a nudge' : 'a worked step'}.`
              : 'Right. First try, no hints.'
        : right >= 0
          ? `Not quite. It’s ${qu.options[right]}.`
          : 'Not quite.'
    : retrying
      ? 'Not this one. Try once more, or ask to be shown.'
      : null
  return (
    <main className="mv-room mv-practice">
      <RoomBar leave="Arena">
        <span className="an-chip">{LOOP_MODE_LINE[q.mode]}</span>
        <span className="mv-prac-dots" aria-label={`Question ${log.length + (res ? 0 : 1)} of ${desk.n}`}>
          {Array.from({ length: desk.n }, (_, i) => (
            <i key={i} className={cx({ on: i === log.length - (res ? 1 : 0), done: i < log.length - (res ? 1 : 0) })} />
          ))}
        </span>
      </RoomBar>
      <section className="mv-prac">
        <article key={aid} className="mv-q an-raised" aria-labelledby={`p-${aid}`} aria-busy={busy}>
          <div className="mv-q-top">
            <span className="mv-q-skill">{desk.topics.find((t) => t.topic === q.topic)?.name ?? q.topic}</span>
            <span className="an-chip">{qu.source ?? qu.sources?.[0]?.label ?? 'Question bank'}</span>
          </div>
          <h2 id={`p-${aid}`} style={{ whiteSpace: 'pre-line' }}>{qu.stem ? `${qu.stem}\n\n${qu.text}` : qu.text}</h2>
          <div className="mv-opts-grid" role="radiogroup" aria-labelledby={`p-${aid}`}>
            {qu.options.map((o, i) => (
              <button
                key={o}
                type="button"
                role="radio"
                aria-checked={pick === i}
                disabled={!!res || busy || tried.includes(i)}
                className={cx('mv-opt', { 'is-right': !!res && i === right, 'is-wrong': tried.includes(i) || (!!res && pick === i && i !== right && !ok) })}
                onClick={() => setPick(i)}
              >
                <span className="mv-opt-key" aria-hidden="true">{'ABCD'[i]}</span>
                {o}
              </button>
            ))}
          </div>
          {verdict && (
            <p className={cx('mv-verdict', res && ok ? 'is-right' : 'is-wrong')} role="status">
              <b>{verdict}</b> {res?.solution ?? ''}
            </p>
          )}
          {err && <p className="mv-verdict is-wrong" role="alert">{err}</p>}
          <div className="mv-q-foot is-in">
            {res ? (
              <button type="button" className="pill accent" disabled={busy} onClick={next}>
                {log.length >= desk.n ? 'Finish' : 'Next question'}
              </button>
            ) : (
              <>
                {confirmish && (
                  <button type="button" className="pill ghosted" disabled={busy} onClick={() => void reveal()}>Show me</button>
                )}
                <button type="button" className="pill accent" disabled={pick == null || busy} onClick={() => void check()}>
                  {err ? 'Try again' : retrying ? 'Check again' : 'Check'}
                </button>
              </>
            )}
          </div>
        </article>

        {!confirmish && (
          <aside className="mv-hints" aria-label="Hints">
            <h3 className="mv-hints-h">Stuck?</h3>
            <ol>
              {HINT_RUNGS.map((h, i) => {
                const open = rung > i
                const text = i < 2 ? (texts[i] ?? '…') : right >= 0 ? `${qu.options[right]}. ${res?.solution ?? ''}` : '…'
                return (
                  <li key={h} className={cx('mv-hint', open ? 'an-raised is-open' : 'an-quiet')} style={{ '--i': i } as CSSProperties}>
                    {open ? (
                      <>
                        <span className="an-meta">{h}</span>
                        <p>{text}</p>
                      </>
                    ) : (
                      <button type="button" disabled={!!res || rung !== i || busy} onClick={() => openRung(i)}>
                        <b>{h}</b>
                        <small>{i === 0 ? 'Which way to think' : i === 1 ? 'One step, worked' : 'The answer, then why'}</small>
                      </button>
                    )}
                  </li>
                )
              })}
            </ol>
          </aside>
        )}
      </section>
    </main>
  )
}

function PracticeDesk({ room, qs, live }: { room: string; qs: PracticeQ[]; live: boolean }) {
  const [at, setAt] = useState(0)
  const [pick, setPick] = useState<number | null>(null)
  const [rung, setRung] = useState(0)
  const [checked, setChecked] = useState(false)
  const [log, setLog] = useState<{ ok: boolean; hints: number }[]>([])
  /* live only: the server's check for this question, its hint texts, every try (for finish), and the refusal line */
  const [res, setRes] = useState<DeskCheck | null>(null)
  const [texts, setTexts] = useState<Record<number, string>>({})
  const [tries, setTries] = useState<DeskTry[]>([])
  const [solo, setSolo] = useState<{ alone: number; tried: number } | null>(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const q = qs[at]
  if (!q) {
    const clean = log.filter((l) => l.ok && !l.hints).length
    return (
      <main className="mv-room mv-practice">
        <RoomBar leave="Arena" />
        <section className="mv-brief an-raised" aria-label="Practice done">
          <h1>
            {log.filter((l) => l.ok).length} of {log.length} right, {clean} with no hints
          </h1>
          <div className="mv-done-dots" aria-hidden="true">
            {log.map((l, i) => (
              <i key={i} className={cx(l.ok ? (l.hints ? 'is-hinted' : 'is-clean') : 'is-miss')} />
            ))}
          </div>
          <p className="mv-brief-plux">
            <MascotIcon size={22} className="an-plux" /> Hinted answers count as practice. The clean ones go toward proof.
          </p>
          {solo && <p className="an-meta">In your practice log: {solo.alone} of {solo.tried} alone, all time.</p>}
          <a className="pill go accent" href="#arena">
            Back to Arena
          </a>
        </section>
      </main>
    )
  }
  const shown = rung >= 3
  /* the key: the sample's own, or the server's once it has checked (or shown) this question */
  const right = live ? (res?.answer_index ?? -1) : q.right
  const why = live ? (res?.solution ?? '') : q.why
  const ok = live ? res?.correct === true : pick === q.right
  async function check() {
    if (busy) return
    if (!live) {
      setChecked(true)
      setLog((l) => [...l, { ok: pick === q!.right && !shown, hints: rung }])
      arena.tries.push({ ok: pick === q!.right && !shown, hints: rung })
      return
    }
    if (shown) {
      // already revealed on the server (the third rung); this only moves on
      setChecked(true)
      setLog((l) => [...l, { ok: false, hints: rung }])
      return
    }
    setBusy(true)
    setErr(null)
    try {
      const r = await checkDesk(room, q!.id, pick, false)
      setRes(r)
      setChecked(true)
      setLog((l) => [...l, { ok: r.correct === true, hints: rung }])
    } catch (e) {
      setErr(deskError(e, 'checked'))
    } finally {
      setBusy(false)
    }
  }
  async function openRung(i: number) {
    if (!live) return setRung(i + 1)
    if (busy) return
    setErr(null)
    if (i < 2) {
      setRung(i + 1)
      setTexts((t) => ({ ...t, [i]: '…' }))
      deskHint(q!.id, (i + 1) as 1 | 2)
        .then((h) => setTexts((t) => ({ ...t, [i]: h.text })))
        .catch(() => setTexts((t) => ({ ...t, [i]: 'The hint didn’t load. Try the next rung, or ask again later.' })))
      return
    }
    // the answer rung: the server reveals it (and counts nothing on this question); the rung opens only after a 2xx
    setBusy(true)
    try {
      setRes(await checkDesk(room, q!.id, null, true))
      setRung(3)
    } catch (e) {
      setErr(deskError(e, 'shown'))
    } finally {
      setBusy(false)
    }
  }
  async function next() {
    if (busy) return
    const all = live ? [...tries, { item_id: q!.id, response: shown ? null : pick, shown, hints: rung }] : tries
    if (live && at === qs.length - 1) {
      // the desk is recorded on the server; the end shows only after a 2xx
      setBusy(true)
      setErr(null)
      try {
        const d = await finishDesk(room, all)
        setSolo(d.solo)
      } catch (e) {
        setErr(deskError(e, 'saved'))
        return
      } finally {
        setBusy(false)
      }
    }
    setTries(all)
    setAt((a) => a + 1)
    setPick(null)
    setRung(0)
    setChecked(false)
    setRes(null)
    setTexts({})
  }
  return (
    <main className="mv-room mv-practice">
      <RoomBar leave="Arena">
        <span className="an-chip">Hints are free</span>
        {!live && <span className="an-chip is-warn">Sample questions, not counted</span>}
        <span className="mv-prac-dots" aria-label={`Question ${at + 1} of ${qs.length}`}>
          {qs.map((_, i) => (
            <i key={i} className={cx({ on: i === at, done: i < at })} />
          ))}
        </span>
      </RoomBar>
      <section className="mv-prac">
        <article key={q.id} className="mv-q an-raised" aria-labelledby={`p-${q.id}`} aria-busy={busy}>
          <div className="mv-q-top">
            <span className="mv-q-skill">{q.skill}</span>
            <span className="an-chip">{q.source}</span>
          </div>
          <h2 id={`p-${q.id}`} style={{ whiteSpace: 'pre-line' }}>{q.q}</h2>
          <div className="mv-opts-grid" role="radiogroup" aria-labelledby={`p-${q.id}`}>
            {q.options.map((o, i) => (
              <button
                key={o}
                type="button"
                role="radio"
                aria-checked={pick === i}
                disabled={checked || busy}
                className={cx('mv-opt', { 'is-right': (checked || shown) && i === right, 'is-wrong': checked && pick === i && i !== right && !ok })}
                onClick={() => setPick(i)}
              >
                <span className="mv-opt-key" aria-hidden="true">
                  {'ABCD'[i]}
                </span>
                {o}
              </button>
            ))}
          </div>
          {checked && (
            <p className={cx('mv-verdict', ok ? 'is-right' : 'is-wrong')} role="status">
              <b>{shown ? 'Shown, not counted.' : ok ? (rung ? `Right, with ${rung === 1 ? 'a nudge' : 'a worked step'}.` : 'Right. First try, no hints.') : right >= 0 ? `Not quite. It’s ${q.options[right]}.` : 'Not quite.'}</b> {why}
            </p>
          )}
          {err && (
            <p className="mv-verdict is-wrong" role="alert">
              {err}
            </p>
          )}
          <div className="mv-q-foot is-in">
            {checked ? (
              <button type="button" className="pill accent" disabled={busy} onClick={next}>
                {err && at === qs.length - 1 ? 'Try again' : at === qs.length - 1 ? 'Finish' : 'Next question'}
              </button>
            ) : (
              <button type="button" className="pill accent" disabled={(pick == null && !shown) || busy} onClick={check}>
                {err ? 'Try again' : shown ? 'Got it' : 'Check'}
              </button>
            )}
          </div>
        </article>

        {/* The hint ladder: each rung is one tap, costs nothing, and is said out loud on the result. */}
        <aside className="mv-hints" aria-label="Hints">
          <h3 className="mv-hints-h">Stuck?</h3>
          <ol>
            {HINT_RUNGS.map((h, i) => {
              const open = rung > i
              const text = live ? (i < 2 ? (texts[i] ?? '…') : right >= 0 ? `${q.options[right]}. ${why}` : '…') : i < 2 ? q.hints[i as 0 | 1] : `${q.options[q.right]}. ${q.why}`
              return (
                <li key={h} className={cx('mv-hint', open ? 'an-raised is-open' : 'an-quiet')} style={{ '--i': i } as CSSProperties}>
                  {open ? (
                    <>
                      <span className="an-meta">{h}</span>
                      <p>{text}</p>
                    </>
                  ) : (
                    <button type="button" disabled={checked || rung !== i || busy} onClick={() => openRung(i)}>
                      <b>{h}</b>
                      <small>{i === 0 ? 'Which way to think' : i === 1 ? 'One step, worked' : 'The answer, then why'}</small>
                    </button>
                  )}
                </li>
              )
            })}
          </ol>
        </aside>
      </section>
    </main>
  )
}

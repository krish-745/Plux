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
import { GOAL, GRADING_STEPS, HINT_RUNGS, MOCK, OA, mockSet, PRACTICE, REFLEX, ROOMS, addResult, arena, mark, roomById, saveable, sessionOf, sprintFor, type Answers } from './arena'
import { isSaved, notebook, saveMistake } from './notebook'
import { StudioRoom, StudioShelf } from './StudioRooms'
import './places.css'
import { Deal } from '@/base/motion/Deal'
import { liveOr } from '@/api/client'
import { fetchMock, gradeMock, submitMock, toMockQuestions, type MockGrading } from './arenaApi'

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
  if (kind === 'practice') return <PracticeRoom key={id ?? 'trees'} />
  if (kind === 'studio') return <StudioRoom key={id ?? ''} ws={id} Bar={RoomBar} />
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

      <StudioShelf />

      <section className="mv-sec" aria-labelledby="ar-past">
        <div className="mv-sec-head">
          <h2 id="ar-past">Past results</h2>
          <span className="an-meta">Interviews count as practice until graders agree with people</span>
        </div>
        <PastResults results={arena.results} onOpen={(r) => r.title.startsWith('Technical') && (location.hash = 'arena/room/tech/report')} />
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
  const set = mockSet(paper)
  const [MOCK, setMock] = useState(set.qs)
  const [liveMock, setLiveMock] = useState(false)
  const [phase, setPhase] = useState<'ready' | 'live' | 'results'>('ready')
  const [at, setAt] = useState(0)
  const [answers, setAnswers] = useState<Answers>({})
  const [flagged, setFlagged] = useState<string[]>([])
  const [added, setAdded] = useState(false)
  useEffect(() => {
    let alive = true
    liveOr(fetchMock, null, 'arena mock').then(({ data, live }) => {
      if (!alive || !data) return
      const questions = toMockQuestions(data, set.qs)
      setMock(questions)
      setLiveMock(live && questions !== set.qs)
    })
    return () => {
      alive = false
    }
  }, [set.qs])
  const left = useCountdown(set.mins * 60, phase === 'live')
  useEffect(() => {
    if (phase === 'live' && left === 0) submit()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [left, phase])
  const q = MOCK[at]!
  const done = Object.keys(answers).filter((k) => answers[k] != null).length

  async function submit() {
    let graded = MOCK
    if (liveMock) {
      try {
        const grading = await submitMock(
          MOCK.map((q) => ({ item_id: q.id, response: answers[q.id] == null ? null : answers[q.id]! })),
          set.mins * 60 - left
        )
        // The server grades the live mock: its results set each question's right answer, so the marks below match it.
        graded = gradeMock(MOCK, answers, grading as MockGrading)
        setMock(graded)
      } catch {
        // GAP: a live mock that fails to submit has no answer key on the client, so it marks nothing right (backend down).
      }
    }
    const m = mark(graded, answers)
    addResult({ room: 'oa', title: set.result, state: 'done', agreed: `${m.right} of ${m.of} right`, level: Math.max(1, Math.round((m.right / m.of) * 4)) })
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
          <p className="mv-brief-plux">
            <MascotIcon size={22} className="an-plux" /> Short on purpose. The real one is in {set.daysTo} days.
          </p>
          <button type="button" className="pill go accent" onClick={() => setPhase('live')}>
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
          <Timer left={left} total={set.mins * 60} />
        </RoomBar>
        <section className="mv-q-wrap">
          <nav className="mv-q-nav" aria-label="Questions">
            {MOCK.map((x, i) => (
              <button key={x.id} type="button" className={cx('mv-q-pip', { on: i === at, done: answers[x.id] != null, flag: flagged.includes(x.id) })} aria-current={i === at ? 'step' : undefined} aria-label={`Question ${i + 1}${answers[x.id] != null ? ', answered' : ''}${flagged.includes(x.id) ? ', flagged' : ''}`} onClick={() => setAt(i)}>
                {i + 1}
              </button>
            ))}
          </nav>
          <article key={q.id} className="mv-q an-raised" aria-labelledby={`q-${q.id}`}>
            <div className="mv-q-top">
              <span className="an-meta">
                Question {at + 1} of {MOCK.length}
              </span>
              <MockFlag flagged={flagged.includes(q.id)} onToggle={() => setFlagged((f) => (f.includes(q.id) ? f.filter((x) => x !== q.id) : [...f, q.id]))} />
            </div>
            <h2 id={`q-${q.id}`}>{q.q}</h2>
            <div className="mv-opts-grid" role="radiogroup" aria-labelledby={`q-${q.id}`}>
              {q.options.map((o, i) => (
                <button key={o} type="button" role="radio" aria-checked={answers[q.id] === i} className="mv-opt" onClick={() => setAnswers((a) => ({ ...a, [q.id]: i }))}>
                  <span className="mv-opt-key" aria-hidden="true">
                    {'ABCD'[i]}
                  </span>
                  {o}
                </button>
              ))}
            </div>
          </article>
          <footer className="mv-q-foot">
            <button type="button" className="pill ghosted" disabled={at === 0} onClick={() => setAt((a) => a - 1)}>
              Back
            </button>
            <span className="an-meta">
              {done} of {MOCK.length} answered
            </span>
            {last ? (
              <button type="button" className="pill accent" onClick={submit}>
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

  const m = mark(MOCK, answers)
  const toSave = saveable(MOCK, answers, flagged)
  const sprint = sprintFor(MOCK, answers)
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
              const ok = answers[x.id] === x.right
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
            const ok = answers[x.id] === x.right
            return (
              <div key={x.id} className="mv-save">
                <div className="mv-save-tags">
                  <span className="an-chip">{x.skill}</span>
                  {flagged.includes(x.id) && <span className="an-chip">Flagged</span>}
                  {ok ? <span className="an-chip">Right</span> : <span className="an-chip is-warn">You said {answers[x.id] == null ? 'nothing' : lower(x.options[answers[x.id]!]!)}</span>}
                </div>
                {x.right >= 0 && <SaveMistake q={x.q} saved={isSaved(x.id)} onSave={() => saveMistake(x, answers[x.id])} />}
                <p className="mv-save-why">
                  <b>{x.options[x.right] ?? 'Answer not shown'}.</b> {x.why} <span className="an-meta">{x.source}</span>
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

  /* Keep the newest line in view. */
  const tail = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = tail.current
    if (el) el.scrollTop = el.scrollHeight
  }, [turns])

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
      <div className="mv-stage" ref={tail}>
        <Transcript turns={turns} them={room.role.title} />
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

function PracticeRoom() {
  const [at, setAt] = useState(0)
  const [pick, setPick] = useState<number | null>(null)
  const [rung, setRung] = useState(0)
  const [checked, setChecked] = useState(false)
  const [log, setLog] = useState<{ ok: boolean; hints: number }[]>([])
  // GAP: Practice still runs on the sample PRACTICE set. POST /api/engine2/{sid}/rapid-fire/next serves a live MCQ with no
  // key or hints up front, so wiring it needs an async check in this room (frontend). rapidNext/rapidAnswer in arenaApi.ts.
  const q = PRACTICE[at]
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
          <a className="pill go accent" href="#arena">
            Back to Arena
          </a>
        </section>
      </main>
    )
  }
  const shown = rung >= 3
  const ok = pick === q.right
  function check() {
    setChecked(true)
    setLog((l) => [...l, { ok: pick === q!.right && !shown, hints: rung }])
    arena.tries.push({ ok: pick === q!.right && !shown, hints: rung })
  }
  function next() {
    setAt((a) => a + 1)
    setPick(null)
    setRung(0)
    setChecked(false)
  }
  return (
    <main className="mv-room mv-practice">
      <RoomBar leave="Arena">
        <span className="an-chip">Hints are free</span>
        <span className="mv-prac-dots" aria-label={`Question ${at + 1} of ${PRACTICE.length}`}>
          {PRACTICE.map((_, i) => (
            <i key={i} className={cx({ on: i === at, done: i < at })} />
          ))}
        </span>
      </RoomBar>
      <section className="mv-prac">
        <article key={q.id} className="mv-q an-raised" aria-labelledby={`p-${q.id}`}>
          <div className="mv-q-top">
            <span className="mv-q-skill">{q.skill}</span>
            <span className="an-chip">{q.source}</span>
          </div>
          <h2 id={`p-${q.id}`}>{q.q}</h2>
          <div className="mv-opts-grid" role="radiogroup" aria-labelledby={`p-${q.id}`}>
            {q.options.map((o, i) => (
              <button
                key={o}
                type="button"
                role="radio"
                aria-checked={pick === i}
                disabled={checked}
                className={cx('mv-opt', { 'is-right': (checked || shown) && i === q.right, 'is-wrong': checked && pick === i && i !== q.right })}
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
              <b>{shown ? 'Shown, not counted.' : ok ? (rung ? `Right, with ${rung === 1 ? 'a nudge' : 'a worked step'}.` : 'Right. First try, no hints.') : `Not quite. It’s ${q.options[q.right]}.`}</b> {q.why}
            </p>
          )}
          <div className="mv-q-foot is-in">
            {checked ? (
              <button type="button" className="pill accent" onClick={next}>
                {at === PRACTICE.length - 1 ? 'Finish' : 'Next question'}
              </button>
            ) : (
              <button type="button" className="pill accent" disabled={pick == null && !shown} onClick={check}>
                {shown ? 'Got it' : 'Check'}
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
              const text = i < 2 ? q.hints[i as 0 | 1] : `${q.options[q.right]}. ${q.why}`
              return (
                <li key={h} className={cx('mv-hint', open ? 'an-raised is-open' : 'an-quiet')} style={{ '--i': i } as CSSProperties}>
                  {open ? (
                    <>
                      <span className="an-meta">{h}</span>
                      <p>{text}</p>
                    </>
                  ) : (
                    <button type="button" disabled={checked || rung !== i} onClick={() => setRung(i + 1)}>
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

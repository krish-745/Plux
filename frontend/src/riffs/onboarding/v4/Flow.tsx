/**
 * Riff v2: Lanyard talk. The splash, then a guided chat with Plux that fills in the student's pass, the checks on the
 * left with Plux large, a named-step loader, then the sweep into Today. Plux is one avatar for the whole flow and
 * moves between places, so the splash's Plux is the chat's Plux.
 *
 * Order (PRD v2 03c §3.1): name, consent, a strength and its test-out, the goal, the degree, grades if they want,
 * rapid fire, the week, the voice, their own line, then the plan. Step shapes follow the backend contract; nothing
 * here calls it yet (script.ts holds the samples).
 */
import '@/funda/register'
import '@/funda/tokens.css'
import '@/base/transitions.css'
import '@/base/base.css'
import '@/base/ui.css'
import '@/base/look-ascii.css'
import '@/base/assets.css'
import { theme } from '@/base/theme'
import '@/base/look'
import '@/mvp/mvp.css'
import './flow.css'
import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { toast } from '@/base/glass'
import Toaster from '@/base/glass/Toaster'
import { placeHref } from '@/base/places'
import { goPlace } from '@/base/placeNav'
import Guide, { type GuideHandle } from '@/base/Guide'
import { GATHER, gatherPage } from '@/base/glass/glass-gather'
import Sky from '@/base/Sky'
import { useDials } from '@/base/dials'
import { DONT } from '@/mvp/onboard'
import Splash, { type SplashPhase } from './Splash'
import { BEAM_GATHER, BEAM_IN } from './Beam'
import Talk, { type Composer, type Msg } from './Talk'
import Pass from '@/base/pass/Pass'
import Diagnostic, { type DiagView } from './Diagnostic'
import {
  answerCheck, answerTestout, applyTestout, backgroundValue, checkAnswerBody, draft as readDraft, finishLive, goalsValue, liveGoals, livePrograms, nextCheck, nextTestout, options as loadOptions, pastCoresLive, rememberStudent, saveStep, saveTeach, teachableLive, teachCode,
  sharpenValue, skipCheck, startDraft, toCheckItem, within, type Options, type PastCore
} from './api'

/* The theme boots on the first palette (Walnut, brown) and the dials only switch it once they mount, so the splash
   flashed brown. Pin the app's default before the first paint. */
theme.paletteId = 'Chalkboard'
import Loader from './Loader'
import { post } from '@/api/client'
import { confirmRows, toEditRows, uploadFailed, uploadTranscript, type EditRow, type UploadOut } from './transcript'
import { Background, Consent, Cores, Goals, Grades, Offer, One, Results, Review, Sharpen, Skip, Teach, Time, Voice } from './Cards'
import { t } from './copy'
import { pilotAnswers, pilotChip, pilotDraft, pilotOf, pilotRow, type PilotRow } from './autopilot'
import { DEMO_STUDENTS, demoLocked } from '@/api/demoStudents'
import type { CardFace } from '@/base/pass/badge'
import {
  EMPTY, GOALS, NOT_SURE, PROGRAMMES, TEACHABLE, TESTOUT_N, answerLine, describe, feedbackHoldMs, gapOf, goal, isRight, parseCgpa, parseName,
  parseProgramme, pastCores, planGoalOf, programme, rapidDone, rapidQueue, summary, termLabel, testoutProof,
  testoutQueue, type Answer, type Item, type Profile
} from './script'

type Stage = 'splash' | 'talk' | 'diag' | 'load' | 'out'
export type PluxAt = 'splash' | 'hero' | 'chat' | 'diag' | 'load'

const reduced = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms))
const wait = sleep
/** Thrown into a script run that an Edit has replaced, at its next await, so it stops where it stands. */
const ABORT = Symbol('rewound')
type Logged = { v: unknown; said?: string }
/* How long an autopilot answer's card stays up before it's answered, so each step can be seen. */
const PILOT_MS = 1100
/** Plux "types" for about as long as reading the line takes, clamped so it never drags. */
const typingFor = (s: string) => (reduced() ? 80 : Math.min(1100, Math.max(420, s.length * 16)))

/** Sample transcript rows for the upload path: the riff reads no file (T205 reads it server-side, once wired). */
const SAMPLE_ROWS: EditRow[] = [
  { id: 0, term: 1, code: 'Calculus', printed: '', matched: false, name: '', credits: null, grade: 'AB', raw: '', noGrade: false, low: false, notes: [] },
  { id: 1, term: 1, code: 'Programming and Data Structures', printed: '', matched: false, name: '', credits: null, grade: 'BB', raw: '', noGrade: false, low: false, notes: [] },
  { id: 2, term: 2, code: 'Discrete Mathematics', printed: '', matched: false, name: '', credits: null, grade: 'BC', raw: '', noGrade: false, low: false, notes: [] }
]
const RAPID_SECS = 60
const LESSON_MINS = 3
const CGPA_MAX = 10

/** The proof days a week the plan aims at: sittings that fit the hours, 2 to 7. */
const daysFor = (hours: number, session: number) => Math.min(7, Math.max(2, Math.round((hours * 60) / session)))

export default function Flow() {
  const [stage, setStage] = useState<Stage>('splash')
  const [phase, setPhase] = useState<SplashPhase>('pre')
  const [at, setAt] = useState<PluxAt>('splash')
  const [rise, setRise] = useState<'pre' | 'up' | 'done'>('pre')
  const guide = useRef<GuideHandle>(null)
  const [host, setHost] = useState<HTMLElement | null>(null)
  useEffect(() => setHost(document.body), [])
  const [over, setOver] = useState(false)
  const skipped = useRef(false)
  /* Resolves when the splash field has drawn its first frames; Flow waits on it (900 ms at most) before the rise. */
  const drawn = useRef<{ done: boolean; wake?: () => void }>({ done: false })
  const onDrawn = useCallback(() => {
    drawn.current.done = true
    drawn.current.wake?.()
  }, [])

  /* the conversation */
  const [mode, setMode] = useState<'hero' | 'split'>('hero')
  const [heroNote, setHeroNote] = useState<string | null>(null)
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [typing, setTyping] = useState(false)
  const [face, setFace] = useState<CardFace>({ term: termLabel() })
  const [composer, setComposer] = useState<Omit<Composer, 'onSend'>>({ placeholder: t('helloHint'), off: true })
  const [diag, setDiag] = useState<DiagView | null>(null)
  const [loadSteps, setLoadSteps] = useState<string[] | null>(null)
  const p = useRef<Profile>({ ...EMPTY })
  const draftId = useRef<string | null>(null)
  /** the transcript the student picked; read after finish, when the student id exists */
  const keptFile = useRef<File | null>(null)
  /* The live onboarding options (goal ids, programmes), loaded once; null when the backend is down. */
  const optsP = useRef<Promise<Options | null> | null>(null)
  const getOpts = () => (optsP.current ??= within(loadOptions()))
  /* Saves run one at a time, in order: each PATCH rewrites the draft's facts, so two at once can lose a step. The
     check and finish wait for the queue. A failed save is logged, and finishLive's next_step names what's missing. */
  const saving = useRef<Promise<unknown>>(Promise.resolve())
  /* Every step saved, in order, so finish can send them again to a fresh draft when the first one never started (the
     backend was down at the start) or a save failed: the answers are never handed off unsaved. */
  const journal = useRef<{ step: string; value: Record<string, unknown> }[]>([])
  const unsaved = useRef(false)
  const persist = (step: string, value: Record<string, unknown> | null) => {
    if (!value) return saving.current
    journal.current.push({ step, value })
    const draft = draftId.current
    if (!draft) {
      unsaved.current = true
      return saving.current
    }
    saving.current = saving.current.then(() => saveStep(draft, step, value)).catch((e) => {
      unsaved.current = true
      console.warn(`[funda] onboarding ${step}: not saved`, e)
    })
    return saving.current
  }
  /** The goal and programme pickers' lists: the live ones once options load, the samples until then (or offline). */
  const lists = useRef({ goals: GOALS, programmes: PROGRAMMES })
  const cards = useRef(new Map<string, () => ReactNode>())
  const listen = useRef<((text: string) => boolean) | null>(null)
  const answerQ = useRef<((pick: string, sure: boolean) => void) | null>(null)
  const loaded = useRef<(() => void) | null>(null)
  const continueQ = useRef<(() => void) | null>(null)
  const ids = useRef(0)
  const id = () => `m${++ids.current}`

  /* Edit: every answer is logged in order. Editing one starts a new run that replays the answers before it at once
     (no cards, no typing), then asks that step again. The old run stops at its next await (ABORT). */
  const runRef = useRef(0)
  const log = useRef<Logged[]>([])
  const replay = useRef<Logged[]>([])
  const pendingEdit = useRef<string | null>(null)
  /* Autopilot (decision 6, autopilot.ts): a demo student's own answers by step name. Each card shows, then takes its
     answer after PILOT_MS. No draft is started or finished, so no new student is made; the app opens as that student. */
  const pilot = useRef<Record<string, Logged> | null>(null)
  const pilotSid = useRef<string | null>(null)
  const pilotFrom = useRef<PilotRow | null>(null)
  const step = useRef('')
  const autoFill = (answer: (a: Logged) => void) => {
    const a = pilot.current?.[step.current]
    if (!a) return
    const r = runRef.current
    setTimeout(() => { if (r === runRef.current) answer(a) }, reduced() ? 150 : PILOT_MS)
  }
  const msgsNow = useRef<Msg[]>([])
  msgsNow.current = msgs
  const quick = () => replay.current.length > 0
  const alive = (r: number) => {
    if (r !== runRef.current) throw ABORT
  }
  /** A logged answer: the next replayed one, recorded again; or null when the step is live. */
  const replayed = () => {
    const e = replay.current.shift()
    if (!e) return null
    const k = log.current.length
    log.current.push(e)
    if (e.said) me(e.said, k)
    return e
  }
  const record = (v: unknown, said?: string) => {
    const k = log.current.length
    log.current.push({ v, said })
    if (said) me(said, k)
  }
  /** After a rewind, the edited words answer the re-asked step if they fit it; otherwise its card waits as usual. */
  const tryEdit = () => {
    const text = pendingEdit.current
    pendingEdit.current = null
    if (text) listen.current?.(text)
  }

  /* The app's own look, exactly as /mvp#welcome sets it: the same dials (Chalkboard palette, the sky, motion curves,
     Plux's hover wake), the ascii look, the welcome screen. Nothing riff-local. */
  useDials(true)
  useEffect(() => {
    void getOpts()
  }, [])
  useEffect(() => {
    document.documentElement.dataset.edition = 'mvp'
    document.documentElement.dataset.screen = 'welcome'
  }, [])

  /* ── the conversation's verbs ─────────────────────────────────────────── */

  const me = (text: string, step?: number) => setMsgs((m) => [...m, { id: id(), from: 'me', text, at: Date.now(), step }])

  /** Plux does something with an answer (saves it to the pass, looks a programme up): a tool call that runs, then lands
      with its result. The student can open it to see what was sent and what came back. */
  const use = useCallback(async (name: string, args: Record<string, unknown>, result: unknown, ms = 650) => {
    const r = runRef.current
    const key = id()
    if (quick()) return setMsgs((m) => [...m, { id: key, from: 'plux', tool: { name, args, result }, at: Date.now() }])
    setMsgs((m) => [...m, { id: key, from: 'plux', tool: { name, args }, at: Date.now() }])
    await wait(reduced() ? 0 : ms)
    alive(r)
    setMsgs((m) => m.map((x) => (x.id === key && x.tool ? { ...x, tool: { ...x.tool, result } } : x)))
    await wait(reduced() ? 0 : 120)
    alive(r)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const say = useCallback(async (text: string) => {
    const r = runRef.current
    if (quick()) return setMsgs((m) => [...m, { id: id(), from: 'plux', text, at: Date.now() }])
    setTyping(true)
    await wait(typingFor(text))
    alive(r)
    setTyping(false)
    setMsgs((m) => [...m, { id: id(), from: 'plux', text, at: Date.now() }])
    await wait(reduced() ? 0 : 160)
    alive(r)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  /** Puts a card in the chat and waits for it. Answered, the card leaves and the answer stays as the student's words. */
  function ask<T>(draw: (done: (v: T, said?: string) => void) => ReactNode, typed?: (text: string) => T | undefined, placeholder = t('typeHint')): Promise<T> {
    const again = replayed()
    if (again) return Promise.resolve(again.v as T)
    return new Promise((resolve) => {
      const key = id()
      let open = true
      const done = (v: T, said?: string) => {
        if (!open) return
        open = false
        cards.current.delete(key)
        listen.current = null
        setMsgs((m) => m.filter((x) => x.id !== key))
        record(v, said)
        setComposer((c) => ({ ...c, off: true, suggestions: undefined }))
        resolve(v)
      }
      cards.current.set(key, () => draw(done))
      setMsgs((m) => [...m, { id: key, from: 'plux', card: key }])
      listen.current = typed
        ? (text) => {
            const v = typed(text)
            if (v === undefined) return false
            done(v, text)
            return true
          }
        : null
      setComposer({ placeholder, off: !typed })
      tryEdit()
      autoFill((a) => done(a.v as T, a.said))
    })
  }

  /** A free answer in the composer, with optional chips under it. */
  function hear<T>(placeholder: string, parse: (text: string) => T | undefined, suggestions?: string[]): Promise<T> {
    const again = replayed()
    if (again) return Promise.resolve(again.v as T)
    return new Promise((resolve) => {
      listen.current = (text) => {
        const v = parse(text)
        if (v === undefined) return false
        listen.current = null
        record(v, text)
        setComposer((c) => ({ ...c, off: true, suggestions: undefined }))
        resolve(v)
        return true
      }
      setComposer({ placeholder, suggestions, off: false })
      tryEdit()
      autoFill((a) => listen.current?.(a.said ?? ''))
    })
  }

  /** The pass changes in front of them, and Plux notices. */
  function stamp(patch: Partial<CardFace>, mood: 'right' | 'firstTry' | 'saved' = 'saved') {
    setFace((f) => ({ ...f, ...patch }))
    if (!quick()) guide.current?.feel(mood)
  }
  async function redescribe() {
    const r = runRef.current
    const d = await describe(p.current)
    alive(r)
    setFace((f) => ({ ...f, intro: d.intro || f.intro, tags: d.tags }))
  }

  /** A run of questions on the left, Plux large beside them. Returns the answers. */
  /** `route` picks the live source: 'check' is the draft's check, 'testout' the strength's test-out (needs the teach
   *  step saved first), null stays on the samples. Each question falls back to its sample alone and asks live again next. */
  async function check(queue: Item[], label: (i: number, item: Item) => string, stop?: (as: Answer[]) => boolean, route: 'check' | 'testout' | null = 'check', draft: string | null = draftId.current): Promise<Answer[]> {
    const again = replayed()
    if (again) return again.v as Answer[]
    const r = runRef.current
    const answers: Answer[] = []
    setAt('diag')
    setStage('diag')
    guide.current?.settle('asking')
    let line = t('checkFirst')
    const nextLive = route === 'testout' ? nextTestout : nextCheck
    const answerLive = route === 'testout' ? answerTestout : answerCheck
    for (let n = 0; n < queue.length; n++) {
      let item = queue[n]!
      let live = false
      if (route && draft) {
        try {
          await saving.current
          const next = await nextLive(draft)
          alive(r)
          if (next.done) break
          const subject = typeof next.subject === 'object' && next.subject ? (next.subject as Record<string, unknown>).name : undefined
          const backendItem = next.question && typeof next.question === 'object' ? toCheckItem(next.question as Record<string, unknown>, subject ? String(subject) : undefined) : null
          if (!backendItem) throw new Error('backend check question has no gradable shape')
          item = backendItem
          live = true
        } catch (e) {
          if (e === ABORT) throw e
          /* This question uses its sample; the next one tries the backend again. */
        }
      }
      setDiag({ q: item, where: label(n, item), say: line })
      const askedAt = Date.now()
      const [pick, sure] = await new Promise<[string, boolean]>((res) => (answerQ.current = (a, b) => res([a, b])))
      alive(r)
      let correct: boolean | undefined
      const dontKnow = pick === DONT
      let shown = ''
      if (live && draft) {
        try {
          const result = await answerLive(draft, checkAnswerBody(item, pick, dontKnow, (Date.now() - askedAt) / 1000))
          alive(r)
          correct = result.correct === true
          shown = typeof result.answer === 'string' ? result.answer : typeof result.answer === 'number' ? String(result.answer) : ''
        } catch (e) {
          if (e === ABORT) throw e
        }
      }
      const scoredItem = correct === undefined ? item : { ...item, right: correct ? pick : shown }
      const a: Answer = { item: scoredItem, pick, dontKnow, sure }
      answers.push(a)
      line = answerLine(a)
      guide.current?.feel(isRight(a) ? (sure ? 'firstTry' : 'right') : a.dontKnow ? 'saved' : 'notYet')
      if (stop?.(answers)) break
    }
    /* The last answer's feedback stays long enough to read (reduced motion doesn't shorten reading), or until Continue.
       None when the live check was already done before a question was asked. */
    if (answers.length) {
      setDiag({ q: answers[answers.length - 1]!.item, where: '', say: line, end: true })
      await Promise.race([sleep(feedbackHoldMs(line)), new Promise<void>((res) => (continueQ.current = res))])
      continueQ.current = null
      alive(r)
    }
    setDiag(null)
    setStage('talk')
    setAt('chat')
    guide.current?.settle(null)
    await wait(reduced() ? 0 : 520)
    alive(r)
    log.current.push({ v: answers })
    return answers
  }

  /* ── the script ───────────────────────────────────────────────────────── */

  /** After finish: send the kept file (the student agreed, Grades card), show the rows to check, save the confirmed ones.
   *  A failed read, an empty one or the "type" route offers the CGPA instead; nothing is saved before Confirm. */
  async function readTranscript(studentId: string, file: File) {
    let out: UploadOut | null = null
    let why = ''
    try { out = await uploadTranscript(studentId, file, p.current.semester ?? undefined) } catch (e) { why = uploadFailed(e); console.warn('[funda] onboarding transcript read', e) }
    const rows = out && out.route !== 'type' ? toEditRows(out.rows) : []
    if (!rows.length) {
      await say(why ? t('readFailed', { why }) : t('readEmpty'))
      const typeIt = await ask<boolean>((done) => <Offer go={t('gradesType')} later={t('gradesSkip')} onPick={(g) => done(g, g ? t('gradesType') : t('gradesSkip'))} />)
      if (!typeIt) return
      await askCgpa(studentId)
      return
    }
    await say(t('readSaid', { rows_n: rows.length }))
    const checked = await ask<EditRow[]>((done) => <Review rows={rows} onDone={(r) => done(r, t('readGo'))} />)
    try {
      const saved = await confirmRows(studentId, checked)
      await say(t('readKept', { rows_n: saved.saved.length }))
    } catch (e) {
      console.warn('[funda] onboarding transcript confirm', e)
      await say(t('readSaveFailed'))
    }
    /* 6 Dec: a transcript gives grades per course, not the CGPA, so it's asked here too ("Not sure" is fine). Without
       it, Plux had nothing to answer "what's my CGPA" with. */
    await askCgpa(studentId)
  }

  /** The CGPA after finish, saved on the student's record (POST /profile, the Plan page's path). A failed save is said
   *  out loud: the student can set it later on the Plan page. */
  async function askCgpa(studentId: string) {
    await say(t('cgpaAsk', { cgpa_max: CGPA_MAX }))
    const cgpa = await hear(t('cgpaHint', { cgpa_eg: '8.2' }), (text) => parseCgpa(text), ['Not sure'])
    p.current.cgpa = cgpa
    if (cgpa === 'unknown') return void (await say(t('cgpaUnknown')))
    try {
      await post(`/api/students/${encodeURIComponent(studentId)}/profile`, { cgpa })
      await say(t('cgpaKept', { cgpa }))
    } catch (e) {
      console.warn('[funda] onboarding cgpa save', e)
      await say(t('cgpaSaveFailed'))
    }
  }

  /** Before finish: when no draft ever started, or a step didn't save, start a fresh draft and send every answer again,
   *  in order. Throws when that fails too, so finish says so and offers a retry. A healthy draft is left alone. */
  async function resave() {
    if (draftId.current && !unsaved.current) return
    if (draftId.current) {
      /* a failed save on a live draft: only a draft that isn't finished yet takes the answers again */
      const d = await readDraft(draftId.current).catch(() => null)
      if (d?.student_id) return
    }
    const fresh = (await startDraft()).id
    for (const { step, value } of journal.current) await saveStep(fresh, step, value)
    draftId.current = fresh
    unsaved.current = false
  }

  async function conversation(run = runRef.current) {
    /* Each answer is saved before the script moves on (the queue keeps them in order). */
    const save = async (step: string, value: Record<string, unknown> | null) => {
      await persist(step, value)
      alive(run)
    }
    /* Waits inside the script stop a replaced run too, and are instant while replaying. */
    const wait = async (ms: number) => {
      await sleep(quick() ? 0 : ms)
      alive(run)
    }
    /* who: the hero ask. The first answer moves the conversation left and drops the pass in. After an Edit back to the
       name, it's asked in the chat instead (the hero is gone). */
    const hello = { id: id(), from: 'plux' as const, text: t('hello'), at: Date.now() }
    const again = replay.current.shift()
    let name: string
    if (again) {
      name = again.v as string
      log.current.push(again)
      setMsgs([hello, { id: id(), from: 'me', text: name, at: Date.now(), step: 0 }])
    } else if (run > 0) {
      setMsgs([hello])
      name = await hear(t('helloHint'), (text) => parseName(text) || undefined)
    } else name = await new Promise<string>((resolve) => {
      const take = (n: string) => {
        listen.current = null
        log.current.push({ v: n, said: n })
        setMsgs([hello, { id: id(), from: 'me', text: n, at: Date.now(), step: 0 }])
        resolve(n)
      }
      listen.current = (text) => {
        /* A demo build's hero chip: that student's answers fill the flow in (autopilot.ts); their id stands for the name. */
        const demo = pilotOf(text)
        if (demo) {
          listen.current = null
          setComposer({ placeholder: t('helloHint'), off: true })
          void pilotRow(demo).then((row) => {
            if (!row) { setHeroNote(t('pilotDown', { sid: demo })); listen.current = hero; setComposer({ placeholder: t('helloHint'), off: false, suggestions: chips }); return }
            pilot.current = pilotAnswers(row)
            pilotSid.current = demo
            pilotFrom.current = row
            take(demo)
          })
          return true
        }
        const n = parseName(text)
        if (!n) {
          setHeroNote(t('nameBad'))
          return true
        }
        take(n)
        return true
      }
      const hero = listen.current
      const chips = demoLocked() ? DEMO_STUDENTS.map(pilotChip) : undefined
      setComposer({ placeholder: t('helloHint'), off: false, suggestions: chips })
      /* ?autopilot=N01 starts it without the chip (rehearsals, screenshots). */
      const asked = pilotChip(new URLSearchParams(location.search).get('autopilot') ?? '')
      if (pilotOf(asked)) hero(asked)
    })
    alive(run)
    /* The draft starts once the name is in, so an autopilot run (decided by the hero chip) never makes one. */
    if (!draftId.current && !pilot.current) {
      try { draftId.current = (await startDraft()).id } catch { /* sample flow remains usable while the API is down */ }
      alive(run)
    }
    p.current.name = name
    await save('who', { name })
    setComposer({ placeholder: t('typeHint'), off: true })
    setMode('split')
    setAt('chat')
    await wait(reduced() ? 0 : 700)
    stamp({ name }, 'right')
    await use('update_pass', { name }, { saved: 'name', shows_on: 'your pass' })
    await say(t('passDrop', { name }))

    /* consent */
    await say(t('consentAsk'))
    step.current = 'consent'
    await ask<void>((done) => <Consent onDone={() => done(undefined, t('consentGo'))} />)
    p.current.consent = true
    await save('consent', { adult: true, store_answers: true })
    await use('save_consent', { over_18: true, keep_answers: true }, { saved: true, kept_on: 'this device' }, 450)

    /* a strength first, then its test-out */
    await say(t('teachAsk'))
    step.current = 'teach'
    const topic = await ask<string | null>(
      (done) => <Teach onDone={(s) => done(s, s ?? t('teachNone'))} />,
      (text) => TEACHABLE.find((s) => s.toLowerCase().includes(text.toLowerCase().trim()) || text.toLowerCase().includes(s.toLowerCase().split(' ')[0]!))
    )
    if (topic) {
      p.current.teach = topic
      stamp({ teach: { topic, proven: false } })
      await say(t('teachOffer', { n: TESTOUT_N, topic }))
      step.current = 'teachOffer'
      const go = await ask<boolean>((done) => <Offer go={t('teachGo')} later={t('teachLater')} onPick={(g) => done(g, g ? t('teachGo') : t('teachLater'))} />)
      if (go) {
        /* Live when the topic is one the backend can test out (GET /teachable, then POST /teach); else the samples. */
        /* A replay (autopilot) runs its test-out on a draft of its own that is never finished (autopilot.ts). */
        let route: 'testout' | null = null
        let td = draftId.current
        try {
          if (!td && pilotFrom.current) td = await within(pilotDraft(pilotFrom.current), 6000)
          alive(run)
          if (td) {
            const code = teachCode(topic, await within(teachableLive(td)))
            alive(run)
            if (code) { await saveTeach(td, code, pilotSid.current ?? undefined); route = 'testout' }
          }
        } catch (e) { if (e === ABORT) throw e }
        /* the live test-out asks TESTOUT_N questions; the sample queue only stands in when a question can't load */
        const own = testoutQueue(topic)
        const queue = route && own.length < TESTOUT_N ? testoutQueue(TEACHABLE[0]!) : own
        const answers = await check(queue, (i) => t('checkWhere', { subject: topic, at: i + 1, n: TESTOUT_N }), undefined, route, td)
        const proof = testoutProof(answers)
        p.current.proof = proof
        const right = answers.filter(isRight).length
        /* a replay's live test-out counts on the student's own record (testout/apply); a new student's counts at finish */
        let onRecord = false
        if (route && td && pilotSid.current && answers.length) {
          try { onRecord = Boolean(await within(applyTestout(td), 20000)); alive(run) } catch (e) { if (e === ABORT) throw e }
        }
        if (proof === 'proven') {
          stamp({ teach: { topic, proven: true } }, 'firstTry')
          await say(t('teachProven', { topic }))
        } else if (proof === 'practising') {
          await say(t('teachClose', { right_n: right, n: answers.length, topic }))
        } else {
          setFace((f) => ({ ...f, teach: undefined }))
          await say(t('teachFresh', { topic }))
        }
        if (onRecord) await say(t('teachRecord'))
      }
    } else {
      await say(t('teachNoneSaid', { lesson_mins: LESSON_MINS }))
    }

    /* the goal, now that they hold something; the pickers draw the live lists (all of the server's goals) */
    const opts = await getOpts()
    alive(run)
    lists.current = { goals: liveGoals(opts), programmes: livePrograms(opts) }
    const L = lists.current
    await say(t('goalAsk'))
    step.current = 'goals'
    const [lead, others] = await ask<[string, string[]]>(
      (done) => <Goals goals={L.goals} onDone={(l, o) => done([l, o], [l, ...o].map((g) => goal(g, L.goals)?.name ?? t('goalNotSure')).join(', '))} />,
      (text) => {
        const g = L.goals.find((x) => text.toLowerCase().includes(x.short.toLowerCase()) || text.toLowerCase().includes(x.name.toLowerCase()))
        if (g) return [g.id, []]
        if (/not sure|no idea|idk|don'?t know/i.test(text)) return [NOT_SURE, []]
        return undefined
      }
    )
    p.current.lead = lead
    p.current.others = others
    const goalsBody = goalsValue(lead, others, opts)
    await save('goals', goalsBody)
    if (lead === NOT_SURE || goalsBody.lead === NOT_SURE) {
      await say(t('sharpenAsk'))
      step.current = 'sharpen'
      p.current.planGoal = await ask<string>((done) => <Sharpen goals={L.goals} onDone={(g) => done(g, goal(g, L.goals)?.name)} />)
      /* a pick the backend can't plan for: an unmapped lead goal is kept as it is ("keep"); only a "not sure" lead
         has nothing to keep (T279 C08: a dropped sharpen made finish refuse) */
      await save('sharpen', sharpenValue(p.current.planGoal, opts) ?? (goalsBody.lead !== NOT_SURE ? { choice: 'keep' } : null))
    }
    const heading = goal(planGoalOf(p.current), L.goals)?.name
    if (heading) {
      stamp({ heading })
      await use('update_pass', { heading }, { saved: 'heading', shows_on: 'your pass' })
    }
    await redescribe()

    /* the degree it has to fit */
    await say(t('progAsk'))
    step.current = 'background'
    const [prog, sem] = await ask<[string, number]>(
      (done) => <Background programmes={L.programmes} onDone={(pr, s) => done([pr, s], `${programme(pr, L.programmes)?.short}, semester ${s}`)} />,
      (text) => {
        const typed = parseProgramme(text)
        const pr = typed && programme(typed, L.programmes) ? typed : L.programmes.find((x) => text.toLowerCase().includes(x.short.toLowerCase()))?.id ?? typed
        const s = Number(text.match(/\b([1-8])\b/)?.[1])
        return pr && s ? [pr, s] : undefined
      }
    )
    p.current.programme = prog
    p.current.semester = sem
    const prg = programme(prog, L.programmes)
    const progName = prg?.name ?? prog
    await save('background', backgroundValue(progName, sem, [], null, opts))
    /* The live earlier cores carry the codes not_passed needs; the sample names stand in when the backend is down. */
    const liveCores: PastCore[] | null = opts ? await within(pastCoresLive(sem, backgroundValue(progName, sem, [], null, opts).programme)) : null
    alive(run)
    stamp({ line: `${prg?.short} · Semester ${sem}` })
    await use('look_up_programme', { programme: prg?.short ?? prog, semester: sem }, { cores_so_far: liveCores?.length ?? pastCores(prog, sem).length, from: 'the programme’s course list' }, 800)
    await redescribe()
    if (prog === 'econ') await say(t('progEcon'))
    if (prog === 'other') await say(t('progOther'))
    else if (prog !== 'econ' && prg && !prg.covered) await say(t('progUncovered', { programme: prg.short }))
    const coresN = liveCores?.length ?? pastCores(prog, sem).length
    if (coresN) {
      await say(t('coresAsk', { cores_n: coresN }))
      step.current = 'cores'
      p.current.notPassed = await ask<string[]>((done) => <Cores programme={prog} semester={sem} cores={liveCores ?? undefined} onDone={(off) => done(off, t('coresGo'))} />)
      // sample names (backend down) aren't codes, so backgroundValue sends none of them
      if (p.current.notPassed.length) await save('background', backgroundValue(progName, sem, p.current.notPassed, liveCores, opts))
    } else await say(t('coresNone'))
    /* claims after background: they depend on the plan goal and the programme, and a goals or programme change drops
       them on the server. GAP: the riff asks no self-rated levels (its test-out is sample-only), so none are sent. */
    await save('claims', { levels: {} })

    /* grades: optional, never on the pass */
    await say(t('gradesAsk'))
    step.current = 'grades'
    const [way, file] = await ask<['upload' | 'type' | 'skip', File | undefined]>((done) => (
      <Grades onPick={(w, f) => done([w, f], w === 'upload' ? t('gradesUpload') : w === 'type' ? t('gradesType') : t('gradesSkip'))} />
    ))
    if (way === 'type') {
      await say(t('cgpaAsk', { cgpa_max: CGPA_MAX }))
      step.current = 'cgpa'
      const cgpa = await hear(t('cgpaHint', { cgpa_eg: '8.2' }), (text) => parseCgpa(text), ['Not sure'])
      p.current.cgpa = cgpa
      // the typed CGPA rides the background step (0 to 10); "not sure" sends nothing
      if (typeof cgpa === 'number') await save('background', backgroundValue(progName, sem, p.current.notPassed, liveCores, opts, cgpa))
      await say(cgpa === 'unknown' ? t('cgpaUnknown') : t('cgpaKept', { cgpa }))
    } else if (way === 'upload' && file && draftId.current) {
      /* live: the file is read once the student exists (the route needs the id), see readTranscript below */
      keptFile.current = file
      await say(t('readLater'))
    } else if (way === 'upload') {
      /* backend down: sample rows only, labelled as such */
      await say(t('readSaid', { rows_n: SAMPLE_ROWS.length }))
      await ask<void>((done) => <Review sample rows={SAMPLE_ROWS} onDone={() => done(undefined, t('readGo'))} />)
      await say(t('readKept', { rows_n: SAMPLE_ROWS.length }))
    }

    /* rapid fire on the goal's top subjects */
    const queue = rapidQueue(planGoalOf(p.current), p.current.teach)
    let gap: string | null = null
    let rapidN = 0
    if (queue.length) {
      await say(t('checkOffer', { rapid_secs: RAPID_SECS, rapid_n: Math.min(queue.length, 5) }))
      step.current = 'rapid'
      const go = await ask<boolean>((done) => <Offer go={t('checkGo')} later={t('checkSkip')} onPick={(g) => done(g, g ? t('checkGo') : t('checkSkip'))} />)
      if (go) {
        const answers = await check(queue, (i, item) => t('checkWhere', { subject: item.subject, at: i + 1, n: queue.length }), (as) => rapidDone(as, queue))
        const rows = summary(answers)
        const right = answers.filter(isRight).length
        gap = gapOf(answers)
        rapidN = rows.length
        stamp({})
        await say(gap ? t('checkDone', { right_n: right, asked_n: answers.length, gap }) : t('checkClean', { right_n: right, asked_n: answers.length }))
        await ask<void>((done) => (
          <>
            <Results rows={rows} />
            <One label={t('checkNext')} onClick={() => done(undefined)} />
          </>
        ))
      } else {
        await saving.current
        if (draftId.current) await skipCheck(draftId.current).catch((e) => console.warn('[funda] onboarding check skip failed', e))
        alive(run)
        await say(t('checkSkipped'))
      }
    }

    /* the week */
    await say(t('timeAsk'))
    step.current = 'time'
    const [hours, session, learnBy] = await ask<[number, number, string[]]>((done) => (
      <Time onDone={(h, s, by) => done([h, s, by], `${h} hours a week, ${s} minutes at a time`)} />
    ))
    Object.assign(p.current, { hours, session, learnBy })
    await save('time', { hours_per_week: hours, session_minutes: session, learn_by: learnBy })
    if (!quick()) toast.success(t('weekSet', { hours, session }), { duration: 2500 })
    const days = daysFor(hours, session)
    stamp({ days: { kept: 0, target: days } })
    await redescribe()

    /* the voice: heard, not described */
    await say(t('voiceAsk'))
    step.current = 'voice'
    p.current.voice = await ask<string>((done) => (
      <Voice onHear={() => guide.current?.feel('right')} onDone={(v) => done(v, t('voiceGo'))} />
    ))
    await save('voice', { voice: p.current.voice })

    /* their own line, optional */
    await say(t('aboutAsk'))
    step.current = 'about'
    const about = await ask<string>(
      (done) => <Skip label={t('aboutSkip')} onClick={() => done('', t('aboutSkip'))} />,
      (text) => text.trim().slice(0, 120) || undefined,
      t('aboutHint')
    )
    if (about) {
      p.current.about = about
      await redescribe()
      guide.current?.feel('right')
      await say(t('aboutKept'))
    }

    /* finish */
    await say(t('finishAsk', { name }))
    step.current = 'finish'
    await ask<void>((done) => <One label={t('finishGo')} onClick={() => done(undefined, t('finishGo'))} />)
    if (pilotSid.current) rememberStudent({ student_id: pilotSid.current })
    else if (draftId.current) {
      await saving.current
      let made: string | null = null
      /* the plan is built from the saved answers: a failed finish says so and offers a retry, and never lands on
         another student's Today (it used to fall through to the default student, 6 Dec). A finish with no student id
         is a failure too. From the third try the line says to wait first; the draft lives only in this page, so it stays here. */
      for (let tries = 1; ; tries++) {
        try {
          await resave()
          const r = await finishLive(draftId.current!)
          if (!r.student_id) throw new Error('finish returned no student id')
          made = rememberStudent(r)
          break
        } catch (e) { console.warn('[funda] onboarding finish', e) }
        alive(run)
        await say(t(tries >= 3 ? 'finishStuck' : 'finishFailed'))
        await ask<void>((done) => <One label={t('finishRetry')} onClick={() => done(undefined, t('finishRetry'))} />)
        alive(run)
      }
      if (made && keptFile.current) await readTranscript(made, keptFile.current)
      keptFile.current = null
      alive(run)
    }
    const subject = gap ?? p.current.teach ?? (planGoalOf(p.current) ? goal(planGoalOf(p.current))?.name : null) ?? 'the basics'
    setAt('load')
    setStage('load')
    guide.current?.settle('thinking')
    const checked = (p.current.proof && p.current.proof !== 'new' ? 1 : 0) + rapidN
    setLoadSteps([
      t('loadSave'),
      ...(checked ? [t('loadChecked', { subjects_n: checked })] : []),
      t('loadWeek', { subject }),
      t('loadHours', { hours }),
      t('loadToday')
    ])
    await new Promise<void>((r) => (loaded.current = r))
    alive(run)
    guide.current?.settle(null)
    setStage('out')
    /* Today's code loads while the glow rises over the screen, so the hold under it is short. */
    const ready = import('@/riffs/today/v3/Today').catch(() => {})
    await Promise.all([wait(reduced() ? 0 : 900), ready])
    /* Onward to Today where it lives now (its pinned version, places.ts), in place: the glow stays over the swap, then
       rises off the top to show Today (placeNav.ts 'sweep', transitions.css). A reload here flashed a blank page. */
    void goPlace(placeHref('today'), 'sweep')
  }

  /* ── the splash, as a script ─────────────────────────────────────────── */
  /* Ribbons in, Plux rises sharp out of the glow, grins, holds half a second past the grin, then everything whips up
     and Plux settles above the first question. */
  const started = useRef(false)
  const begin = useCallback(() => {
    if (started.current) return
    started.current = true
    setStage('talk')
    start(0)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function start(run: number) {
    conversation(run).catch((e) => {
      if (e !== ABORT) throw e
    })
  }

  /** Edit on one of the student's answers: everything after it goes, the pass and profile go back, and it's asked again. */
  function rewind(msgId: string, text: string) {
    const k = msgsNow.current.find((m) => m.id === msgId)?.step
    if (k == null) return
    const keep = log.current.slice(0, k)
    runRef.current += 1
    replay.current = keep
    log.current = []
    pendingEdit.current = text
    pilot.current = null
    pilotSid.current = null
    pilotFrom.current = null
    cards.current.clear()
    listen.current = null
    answerQ.current = null
    continueQ.current = null
    loaded.current = null
    p.current = { ...EMPTY }
    setMsgs([])
    setTyping(false)
    setDiag(null)
    setFace({ term: termLabel() })
    setComposer({ placeholder: t('typeHint'), off: true })
    guide.current?.settle(null)
    start(runRef.current)
  }

  useEffect(() => {
    let live = true
    const run = async () => {
      if (reduced()) {
        setPhase('out')
        setRise('done')
        setAt('hero')
        begin()
        return
      }
      /* Wait for the light's first frame (at most 0.9 s) so nothing starts while the shader compiles. */
      await Promise.race([wait(900), new Promise<void>((r) => (drawn.current.done ? r() : (drawn.current.wake = r)))])
      if (!live) return
      /* The streams rise from both bottom corners and curve in to the point (Beam: each head lands by BEAM_IN). */
      setPhase('in')
      await wait(BEAM_IN - 60)
      if (!live || skipped.current) return
      /* They drain into the point and it flares. */
      setPhase('gather')
      await wait(BEAM_GATHER - 80)
      if (!live || skipped.current) return
      /* Only now does Plux pop out of the light. */
      setRise('up')
      await wait(340)
      if (!live || skipped.current) return
      setRise('done')
      setPhase('hold')
      guide.current?.feel('firstTry', 950)
      await wait(950)
      if (!live || skipped.current) return
      /* The delight carries into the hero: the design system's ripple (the one every toast runs) leans the page in to
         Plux and runs out of it, and the splash fades under the crest (flow.css, .v2-splash[data-phase='out']). */
      setPhase('out')
      strike()
      setAt('hero')
      await wait(520)
      if (!live || skipped.current) return
      begin()
    }
    void run()
    return () => {
      live = false
    }
  }, [begin])

  /** The strike: the splash has just cut to its flat ground (flow.css), so two frames on the kit's picture of the page
      matches the page exactly; then the ripple runs. */
  function strike() {
    requestAnimationFrame(() => requestAnimationFrame(ripple))
  }

  /** The kit's ripple, out of Plux: it stays live while the page around it leans in and lets go. */
  function ripple() {
    const plux = document.querySelector<HTMLElement>('.v2-plux')
    const box = plux?.getBoundingClientRect()
    const at = box ? { x: box.left + box.width / 2, y: box.top + box.height / 2 } : { x: innerWidth / 2, y: innerHeight * 0.44 }
    /* Plux is left out of the picture and stands over the field while it runs, live and whole. The span is the kit's
       own, as on a toast and the / bar: one ripple across the app (lead, 5 Dec). */
    if (!gatherPage(at, { skip: (el) => el === plux })) return
    setOver(true)
    setTimeout(() => setOver(false), GATHER.in + GATHER.release + 60)
  }

  const skip = useCallback(() => {
    if (skipped.current || started.current) return
    skipped.current = true
    setPhase('out')
    strike()
    setRise('done')
    setAt('hero')
    begin()
  }, [begin])

  const onSend = useCallback((text: string) => {
    setHeroNote(null)
    if (listen.current?.(text)) return
    me(text)
    say(t('typeTap')).catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [say])

  return (
    <div className="v2" data-stage={stage} data-mode={mode}>
      {/* The welcome screen's ground (OnboardingScreen): the deep chalkboard ground and the sky's glow masked to rise from
          below. No wordmark (product lead). Once the chat opens, the ground is clipped into the product's frame (agent.css). */}
      <div className="v2-ground" aria-hidden="true">
        <div className="stg">
          <div className="stg-glow">
            <Sky still />
          </div>
        </div>
      </div>
      <div className="v2-frame" aria-hidden="true" />
      <Splash phase={phase} onSkip={skip} onReady={onDrawn} />
      {/* Plux lives outside .v2 (a fixed box is its own stacking context) so it can stand over the ripple's field. */}
      {host && createPortal(
        <div className="v2-plux" data-at={at} data-stage={stage} data-over={over || undefined} data-rise={rise === 'done' ? undefined : rise}>
          <Guide ref={guide} size={200} tone="Paper" />
        </div>,
        host
      )}
      {stage !== 'splash' && (
        <Talk
          mode={mode}
          hero={t('hello')}
          heroNote={heroNote}
          msgs={msgs}
          typing={typing}
          composer={{ ...composer, onSend }}
          renderCard={(m) => (m.card ? cards.current.get(m.card)?.() : null)}
          aside={face.name ? <Pass face={face} roam={false} /> : null}
          tail={loadSteps && <Loader steps={loadSteps} onDone={() => loaded.current?.()} />}
          onEdit={stage === 'talk' && mode === 'split' && !diag && !loadSteps ? rewind : undefined}
        />
      )}
      {diag && <Diagnostic view={diag} onAnswer={(pick, sure) => answerQ.current?.(pick, sure)} onContinue={() => continueQ.current?.()} />}
      <div className="v2-sweep" aria-hidden="true" />
      {/* The app's one toast stack, where it sits on every page: bottom centre with the ripple. The composer is in the left column, so the centre is clear. */}
      <Toaster />
    </div>
  )
}

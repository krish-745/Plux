/**
 * Riff v2: Lanyard talk. The splash, then a guided chat with Plux that fills in the student's pass, the checks on the
 * left with Plux large, a named-step loader, then the sweep into Today. Plux is one avatar for the whole flow and
 * moves between places, so the splash's Plux is the chat's Plux.
 *
 * Order (PRD v2 03c §3.1): name, consent, a strength and its test-out, the goal, the degree, grades if they want,
 * rapid fire, the week, the voice, their own line, then the plan.
 *
 * v5: wired. Every answer is saved to the onboarding backend as it's given (api.ts), the test-out and the rapid fire
 * ask the backend's own checked questions and it grades them, the pass's lines come from the backend (a model through
 * LiteLLM, code when the model is off), and finish makes the student, their starting skill levels and the first plan,
 * shown before the sweep. An Edit replays earlier answers from the log without calling the backend again; the steps
 * after it are asked and saved again.
 */
import LoadError from '@/api/LoadError'
import { noteMiss } from '@/api/client'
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
import { GlassToaster } from '@/base/glass/glass-toast'
import { GLASS_OPTICS } from '@/base/glass/GlassPills'
import Guide, { type GuideHandle } from '@/base/Guide'
import { GATHER, gatherPage } from '@/base/glass/glass-gather'
import Sky from '@/base/Sky'
import { useDials } from '@/base/dials'
import { DONT } from '@/mvp/onboard'
import Splash, { type SplashPhase } from './Splash'
import { lockNotebook, unlockNotebook } from '@/mvp/notebook-lock'
import { BEAM_GATHER, BEAM_IN } from './Beam'
import Talk, { type Composer, type Msg } from './Talk'
import Pass from '@/base/pass/Pass'
import Diagnostic, { type DiagView } from './Diagnostic'
import { placeHref } from '@/base/places'
import * as api from './api'
import { ApiError, responseFor, type ApiNext, type ApiReveal } from './api'
import { errText, makeSaves } from './saves'

/* The theme boots on the first palette (Walnut, brown) and the dials only switch it once they mount, so the splash
   flashed brown. Pin the app's default before the first paint. */
theme.paletteId = 'Chalkboard'
import Loader from './Loader'
import { Background, Consent, CoreGrades, Cores, Goals, Grades, Offer, One, PlanCard, Results, Review, Sharpen, Skip, Teach, Time, Voice } from './Cards'
import { t } from './copy'
import type { CardFace } from '@/base/pass/badge'
import {
  EMPTY, GOALS, LIMITS, NOT_SURE, TEACHABLE, TEACH_CODES, TESTOUT_N, answerLine, coreRows, describe, feedbackHoldMs, gapOf, goal, isRight,
  parseCgpa, parseName, parseProgramme, pastCores, planGoalOf, programme, setCores, setOptions, setTeachable, summary, termLabel,
  testoutProof, toItem, type Answer, type Item, type Profile
} from './script'

type Stage = 'splash' | 'talk' | 'diag' | 'load' | 'out'
export type PluxAt = 'splash' | 'hero' | 'chat' | 'diag' | 'load'

const reduced = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms))
const wait = sleep
/** Thrown into a script run that an Edit has replaced, at its next await, so it stops where it stands. */
const ABORT = Symbol('rewound')
type Logged = { v: unknown; said?: string }
/** Plux "types" for about as long as reading the line takes, clamped so it never drags. */
const typingFor = (s: string) => (reduced() ? 80 : Math.min(1100, Math.max(420, s.length * 16)))

/** Sample transcript rows for the upload path: the riff reads no file (T205 reads it server-side, once wired). */
const SAMPLE_ROWS = [
  { term: 1, course: 'Calculus', grade: 'A' },
  { term: 1, course: 'Programming and Data Structures', grade: 'A-' },
  { term: 2, course: 'Discrete Mathematics', grade: 'B' }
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
  const [finished, setFinished] = useState(false)
  const p = useRef<Profile>({ ...EMPTY })
  const cards = useRef(new Map<string, () => ReactNode>())
  const listen = useRef<((text: string) => boolean) | null>(null)
  const answerQ = useRef<((pick: string, sure: boolean, picks?: string[]) => void) | null>(null)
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

  /** A run of the backend's questions on the left, Plux large beside them: ask for the next one until the backend
      says done, and let it grade each answer. Returns the answers (none when it had nothing to ask). */
  async function check(which: 'testout' | 'check', label: (i: number, item: Item) => string): Promise<Answer[]> {
    const again = replayed()
    if (again) return again.v as Answer[]
    const r = runRef.current
    const id = await draft()
    const next = which === 'testout' ? api.testoutNext : api.checkNext
    const answers: Answer[] = []
    /* A next that fails or times out ends the run here, said out loud, and the backend is told to skip the rest of
       the check (or that's queued for finish), so finish isn't refused (saves.ts). */
    const nextQ = async (): Promise<ApiNext> => {
      const out = await saves.next<ApiNext>(id, which, () => next(id))
      alive(r)
      return out
    }
    let n: ApiNext = await nextQ()
    alive(r)
    if (n.done || !n.question) {
      log.current.push({ v: answers })
      return answers
    }
    setAt('diag')
    setStage('diag')
    guide.current?.settle('asking')
    let line = t('checkFirst')
    let last: Item | null = null
    while (!n.done && n.question) {
      const item = toItem(n)
      last = item
      setDiag({ q: item, where: label(answers.length, item), say: line, multi: item.format === 'msq' })
      const shown = Date.now()
      const [pick, sure, picks] = await new Promise<[string, boolean, string[] | undefined]>((res) => (answerQ.current = (a, b, c) => res([a, b, c])))
      alive(r)
      const dontKnow = pick === DONT
      const graded = await api.answer(id, which, {
        item_id: item.itemId!, dont_know: dontKnow, seconds: Math.round((Date.now() - shown) / 100) / 10,
        ...(dontKnow ? {} : { response: responseFor(item.format, item.options, picks ?? [pick]) })
      }).catch((e: unknown) => {
        /* a grade that didn't land counts as not right; the check goes on (the backend asks the next one) */
        if (e === ABORT) throw e
        toast.error(`That answer wasn’t graded: ${errText(e)}`, { duration: 4000 })
        return { correct: false, dont_know: dontKnow, answer: null }
      })
      alive(r)
      const a: Answer = { item, pick, dontKnow, sure, correct: graded.correct, answer: graded.answer }
      answers.push(a)
      line = answerLine(a)
      guide.current?.feel(isRight(a) ? (sure ? 'firstTry' : 'right') : a.dontKnow ? 'saved' : 'notYet')
      n = await nextQ()
      alive(r)
    }
    /* The last answer's feedback stays long enough to read (reduced motion doesn't shorten reading), or until Continue. */
    setDiag({ q: last!, where: '', say: line, end: true })
    await Promise.race([sleep(feedbackHoldMs(line)), new Promise<void>((res) => (continueQ.current = res))])
    continueQ.current = null
    alive(r)
    setDiag(null)
    setStage('talk')
    setAt('chat')
    guide.current?.settle(null)
    await wait(reduced() ? 0 : 520)
    alive(r)
    log.current.push({ v: answers })
    return answers
  }

  /* ── the backend ──────────────────────────────────────────────────────── */

  /** One onboarding draft per visit; an Edit keeps it (the backend takes a step's answer again). */
  const draftId = useRef<string | null>(null)
  const drafting = useRef<Promise<string> | null>(null)
  /** The strengths list is the slowest read on a cold server, so it starts with the draft, under the splash. */
  const teachList = useRef<Promise<{ subjects: { code: string; name: string }[] }> | null>(null)
  function draft(): Promise<string> {
    if (draftId.current) return Promise.resolve(draftId.current)
    drafting.current ??= Promise.all([api.start(), api.options()]).then(([d, o]) => {
      setOptions(o)
      draftId.current = d.id
      teachList.current = api.teachable(d.id)
      teachList.current.catch(() => {})
      return d.id
    })
    return drafting.current
  }
  /** Failed writes: shown, and the ones that got no answer are sent again before finish (saves.ts). */
  const saves = useRef(makeSaves(api, (msg) => toast.error(msg, { duration: 4000 }))).current
  /** Saves one step through the backend's own validation. Replayed steps (after an Edit) are already saved. */
  async function save(step: string, value: unknown): Promise<unknown> {
    if (quick()) return { saved: step }
    const r = runRef.current
    const out = await saves.save(await draft(), step, value)
    alive(r)
    return out
  }
  /** A call the conversation can go on without: its error is shown and the fallback stands in. */
  async function soft<T>(what: string, call: () => Promise<T>, fallback: T): Promise<T> {
    const r = runRef.current
    const out = await saves.soft(what, call, fallback)
    alive(r)
    return out
  }

  /* ── the script ───────────────────────────────────────────────────────── */

  async function conversation(run = runRef.current) {
    /* the options (programmes, goals) are live before the first card; with no server, say so and stop */
    try {
      await draft()
    } catch {
      drafting.current = null
      noteMiss('onboarding start')
      setHeroNote(t('serverDown'))
      return
    }
    alive(run)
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
      listen.current = (text) => {
        const n = parseName(text)
        if (!n) {
          setHeroNote(t('nameBad'))
          return true
        }
        listen.current = null
        log.current.push({ v: n, said: n })
        setMsgs([hello, { id: id(), from: 'me', text: n, at: Date.now(), step: 0 }])
        resolve(n)
        return true
      }
      setComposer({ placeholder: t('helloHint'), off: false })
    })
    alive(run)
    p.current.name = name
    const saved = save('who', { name })
    setComposer({ placeholder: t('typeHint'), off: true })
    setMode('split')
    setAt('chat')
    await wait(reduced() ? 0 : 700)
    stamp({ name }, 'right')
    await use('save_step', { step: 'who', name }, await saved)
    await say(t('passDrop', { name }))

    /* consent */
    await say(t('consentAsk'))
    await ask<void>((done) => <Consent onDone={() => done(undefined, t('consentGo'))} />)
    p.current.consent = true
    await use('save_step', { step: 'consent', adult: true, store_answers: true }, await save('consent', { adult: true, store_answers: true }), 450)

    /* a strength first, then its test-out: only subjects the backend has checked questions for */
    if (!quick()) {
      const list = teachList.current ?? api.teachable(await draft())
      teachList.current = null
      setTeachable((await soft('load the subjects', () => list.catch(() => api.teachable(draftId.current!)), { subjects: [] })).subjects)
    }
    alive(run)
    await say(t('teachAsk'))
    let topic = await ask<string | null>(
      (done) => <Teach onDone={(s) => done(s, s ?? t('teachNone'))} />,
      (text) => TEACHABLE.find((s) => s.toLowerCase().includes(text.toLowerCase().trim()) || text.toLowerCase().includes(s.toLowerCase().split(' ')[0]!))
    )
    /* The test-out needs this pick saved first (the backend refuses a test-out without one). If the pick can't be
       saved, soft() says so, and we carry on as "none": no test-out is offered, so nothing later runs into that refusal. */
    if (!quick()) {
      const code = topic ? TEACH_CODES.get(topic) ?? null : null
      const notSaved = { error: 'not saved' }
      const saved = await soft<unknown>('save your strength', async () => api.teach(await draft(), code), notSaved)
      await use('save_teach', { subject: topic }, saved)
      if (saved === notSaved) topic = null
    }
    if (topic) {
      p.current.teach = topic
      stamp({ teach: { topic, proven: false } })
      await say(t('teachOffer', { n: TESTOUT_N, topic }))
      const go = await ask<boolean>((done) => <Offer go={t('teachGo')} later={t('teachLater')} onPick={(g) => done(g, g ? t('teachGo') : t('teachLater'))} />)
      if (go) {
        lockNotebook('check') // NB-06
        const answers = await check('testout', (i) => t('checkWhere', { subject: topic, at: i + 1, n: TESTOUT_N })).finally(unlockNotebook)
        const proof = testoutProof(answers)
        p.current.proof = proof
        const right = answers.filter(isRight).length
        if (proof === 'proven') {
          stamp({ teach: { topic, proven: true } }, 'firstTry')
          await say(t('teachProven', { topic }))
        } else if (proof === 'practising') {
          await say(t('teachClose', { right_n: right, n: answers.length, topic }))
        } else {
          setFace((f) => ({ ...f, teach: undefined }))
          await say(t('teachFresh', { topic }))
        }
      }
    } else {
      await say(t('teachNoneSaid', { lesson_mins: LESSON_MINS }))
    }

    /* the goal, now that they hold something */
    await say(t('goalAsk'))
    const [lead, others] = await ask<[string, string[]]>(
      (done) => <Goals onDone={(l, o) => done([l, o], [l, ...o].map((g) => goal(g)?.name ?? t('goalNotSure')).join(', '))} />,
      (text) => {
        const g = GOALS.find((x) => text.toLowerCase().includes(x.short.toLowerCase()) || text.toLowerCase().includes(x.name.toLowerCase()))
        if (g) return [g.id, []]
        if (/not sure|no idea|idk|don'?t know/i.test(text)) return [NOT_SURE, []]
        return undefined
      }
    )
    p.current.lead = lead
    p.current.others = others
    p.current.planGoal = null
    await use('save_step', { step: 'goals', lead, others }, await save('goals', { lead, others }))
    if (lead === NOT_SURE || goal(lead)?.mapped === false) {
      await say(t('sharpenAsk'))
      p.current.planGoal = await ask<string>((done) => <Sharpen onDone={(g) => done(g, goal(g)?.name)} />)
      await use('save_step', { step: 'sharpen', choice: p.current.planGoal }, await save('sharpen', { choice: p.current.planGoal }))
    }
    const heading = goal(planGoalOf(p.current))?.name
    if (heading) stamp({ heading })
    await redescribe()

    /* the degree it has to fit */
    await say(t('progAsk'))
    const [prog, sem] = await ask<[string, number]>(
      (done) => <Background onDone={(pr, s) => done([pr, s], `${programme(pr)?.short}, semester ${s}`)} />,
      (text) => {
        const pr = parseProgramme(text)
        const s = Number(text.match(/\b([1-8])\b/)?.[1])
        return pr && s ? [pr, s] : undefined
      }
    )
    p.current.programme = prog
    p.current.semester = sem
    p.current.notPassed = []
    stamp({ line: `${programme(prog)?.short} · Semester ${sem}` })
    const progName = programme(prog)?.name ?? prog
    const bg = () => ({ programme: progName, semester: sem, not_passed: p.current.notPassed,
      ...(typeof p.current.cgpa === 'number' ? { cgpa: p.current.cgpa } : {}),
      ...(Object.keys(p.current.grades).length ? { grades: p.current.grades } : {}) })
    if (!quick()) {
      await save('background', bg())
      const o = await soft('load your earlier courses', () => api.options({ semester: sem, programme: progName }), { past_cores: [] } as Partial<api.ApiOptions>)
      setCores(prog, sem, o.past_cores ?? [])
    }
    await use('look_up_programme', { programme: progName, semester: sem }, { saved: 'background', cores_so_far: pastCores(prog, sem).length }, 500)
    await redescribe()
    if (prog === 'econ') await say(t('progEcon'))
    if (prog === 'other') await say(t('progOther'))
    const cores = pastCores(prog, sem)
    if (cores.length) {
      await say(t('coresAsk', { cores_n: cores.length }))
      const off = await ask<string[]>((done) => <Cores programme={prog} semester={sem} onDone={(off) => done(off, t('coresGo'))} />)
      p.current.notPassed = coreRows(prog, sem).filter((c) => off.includes(c.name)).map((c) => c.code)
      if (off.length) await use('save_step', { step: 'background', not_passed: p.current.notPassed }, await save('background', bg()))
    } else await say(t('coresNone'))

    /* grades: optional, never on the pass */
    await say(t('gradesAsk'))
    const [way, file] = await ask<['upload' | 'type' | 'skip', string | undefined]>((done) => (
      <Grades onPick={(w, f) => done([w, f], w === 'upload' ? f : w === 'type' ? t('gradesType') : t('gradesSkip'))} />
    ))
    if (way === 'type') {
      await say(t('cgpaAsk', { cgpa_max: CGPA_MAX }))
      const cgpa = await hear(t('cgpaHint', { cgpa_eg: '8.2' }), (text) => parseCgpa(text), ['Not sure'])
      p.current.cgpa = cgpa
      if (cgpa !== 'unknown') await use('save_step', { step: 'background', cgpa: '(kept off your pass)' }, await save('background', bg()), 400)
      await say(cgpa === 'unknown' ? t('cgpaUnknown') : t('cgpaKept', { cgpa }))
      /* T262: a grade point per earlier core they passed, optional; the backend sets the starting levels from them */
      const passed = coreRows(prog, sem).filter((c) => !p.current.notPassed.includes(c.code))
      if (passed.length) {
        const grades = await ask<Record<string, number>>((done) => (
          <CoreGrades rows={passed} onDone={(g) => done(g, Object.keys(g).length ? t('gradesTyped', { grades_n: Object.keys(g).length }) : t('gradesSkip'))} />
        ))
        p.current.grades = grades
        if (Object.keys(grades).length) await use('save_step', { step: 'background', grades: '(kept off your pass)' }, await save('background', bg()), 400)
      }
    } else if (way === 'upload') {
      await say(t('readSaid', { file_name: file ?? 'the file', rows_n: SAMPLE_ROWS.length }))
      await ask<void>((done) => <Review rows={SAMPLE_ROWS} onDone={() => done(undefined, t('readGo'))} />)
      await say(t('readKept', { rows_n: SAMPLE_ROWS.length }))
    }

    /* rapid fire on the goal's top subjects: the backend's check, after the claims step (filled from the strength) */
    if (!quick()) await use('save_step', { step: 'claims', from: 'your strength' }, await saves.claims(await draft()), 400)
    let gap: string | null = null
    let rapidN = 0
    {
      const cap = LIMITS.checkCap
      await say(t('checkOffer', { rapid_secs: RAPID_SECS, rapid_n: cap }))
      const go = await ask<boolean>((done) => <Offer go={t('checkGo')} later={t('checkSkip')} onPick={(g) => done(g, g ? t('checkGo') : t('checkSkip'))} />)
      if (!go && !quick()) await saves.skipCheck(await draft())
      if (go) {
        lockNotebook('rapid-fire') // NB-06
        const answers = await check('check', (i, item) => t('checkWhere', { subject: item.subject, at: i + 1, n: cap })).finally(unlockNotebook)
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
      } else await say(t('checkSkipped'))
    }

    /* the week */
    await say(t('timeAsk'))
    const [hours, session, learnBy] = await ask<[number, number, string[]]>((done) => (
      <Time onDone={(h, s, by) => done([h, s, by], `${h} hours a week, ${s} minutes at a time`)} />
    ))
    Object.assign(p.current, { hours, session, learnBy })
    await use('save_step', { step: 'time', hours_per_week: hours, session_minutes: session, learn_by: learnBy },
      await save('time', { hours_per_week: hours, session_minutes: session, learn_by: learnBy }), 400)
    if (!quick()) toast.success(t('weekSet', { hours, session }), { duration: 2500 })
    const days = daysFor(hours, session)
    stamp({ days: { kept: 0, target: days } })
    await redescribe()

    /* the voice: heard, not described */
    await say(t('voiceAsk'))
    p.current.voice = await ask<string>((done) => (
      <Voice onHear={() => guide.current?.feel('right')} onDone={(v) => done(v, t('voiceGo'))} />
    ))
    await use('save_step', { step: 'voice', voice: p.current.voice }, await save('voice', { voice: p.current.voice }), 300)

    /* their own line, optional */
    await say(t('aboutAsk'))
    const about = await ask<string>(
      (done) => <Skip label={t('aboutSkip')} onClick={() => done('', t('aboutSkip'))} />,
      (text) => text.trim().slice(0, 120) || undefined,
      t('aboutHint')
    )
    p.current.about = about
    if (!quick()) await soft('save your line', async () => api.about(await draft(), about), null)
    /* The pass's lines, now from the backend: a model writes them from what they chose to share (never grades). */
    if (!quick()) {
      const d = await api.describe(await draft()).catch(() => null)
      alive(run)
      if (d) {
        setFace((f) => ({ ...f, intro: d.intro || f.intro, tags: d.tags }))
        await use('write_pass', { from: 'what you shared' }, { intro: d.intro, tags: d.tags, written_by: d.by })
      }
    }
    if (about) {
      guide.current?.feel('right')
      await say(t('aboutKept'))
    }

    /* finish */
    await say(t('finishAsk', { name }))
    await ask<void>((done) => <One label={t('finishGo')} onClick={() => done(undefined, t('finishGo'))} />)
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
    /* finish runs while the loader plays: the student, their starting skill levels and the first plan. Any step whose
       write got no answer earlier is sent once more first. */
    const draftNow = await draft()
    const made = saves.flush().then(() => api.finish(draftNow)).then((r) => ({ ok: true as const, reveal: r.reveal }), async (e: unknown) => {
      /* the proxy can give up while finish still completes: the draft then holds the student and the reveal */
      const d = await api.get(draftNow).catch(() => null)
      return d?.student_id && d.reveal ? { ok: true as const, reveal: d.reveal } : { ok: false as const, error: e }
    })
    await new Promise<void>((r) => (loaded.current = r))
    const out = await made
    alive(run)
    guide.current?.settle(null)
    setLoadSteps(null)
    setStage('talk')
    setAt('chat')
    if (!out.ok) {
      const msg = out.error instanceof ApiError ? out.error.message : 'The server didn’t answer.'
      await say(t('planFailed', { reason: msg }))
      return
    }
    const rv: ApiReveal = out.reveal
    setFinished(true) // the draft is closed now: no more Edits
    try {
      localStorage.setItem('funda.sid', rv.student_id) // the key sid() reads, so every page after this shows them
      localStorage.setItem('funda-student-id', rv.student_id)
      localStorage.setItem('funda.sid', rv.student_id) // the key api/client.ts sid() reads: Today opens as this student
      /* the pass's own words (intro, tags, what they can teach) have no route yet: You v1 reads them from here */
      setFace((f) => { try { localStorage.setItem(`funda.pass.${rv.student_id}`, JSON.stringify({ intro: f.intro, tags: f.tags, teach: f.teach })) } catch { /* private mode */ } return f })
    } catch {
      /* private mode: the id is still on screen */
    }
    await use('finish', { draft: draftId.current }, { student_id: rv.student_id, plan_version: rv.plan.version, semesters: rv.plan.semesters })
    await say(t('planReady', { name, goal: rv.goal }))
    await ask<void>((done) => <PlanCard reveal={rv} onDone={() => done(undefined, t('planGo'))} />)
    setStage('out')
    await wait(reduced() ? 0 : 900)
    window.location.assign(`${placeHref('today')}?sid=${encodeURIComponent(rv.student_id)}`)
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
      if (e === ABORT || run !== runRef.current) return
      console.error(e)
      setTyping(false)
      setDiag(null)
      setLoadSteps(null)
      setStage('talk')
      setAt('chat')
      guide.current?.settle(null)
      const why = e instanceof ApiError ? e.message : t('serverDown')
      setMsgs((m) => [...m, { id: id(), from: 'plux', text: t('stepFailed', { reason: why }), at: Date.now() }])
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
    /* v5: the draft, the options and the strengths list load while the splash plays */
    draft().catch(() => {
      drafting.current = null
    })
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
    /* Plux is left out of the picture and stands over the field while it runs, live and whole. */
    if (!gatherPage(at, { span: Math.max(innerWidth, innerHeight), skip: (el) => el === plux })) return
    setOver(true)
    setTimeout(() => setOver(false), GATHER.in + GATHER.run + 60)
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
      <LoadError what="the setup" />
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
          onEdit={stage === 'talk' && mode === 'split' && !diag && !loadSteps && !finished ? rewind : undefined}
        />
      )}
      {diag && <Diagnostic view={diag} onAnswer={(pick, sure) => answerQ.current?.(pick, sure)} onContinue={() => continueQ.current?.()} />}
      <div className="v2-sweep" aria-hidden="true" />
      {/* The design system's glass toaster, top right here: the chat's composer holds the bottom. */}
      <GlassToaster side="top" align="end" tint={0.5} optics={GLASS_OPTICS} labels={{ less: 'Show less', clear: 'Clear all' }} className="glass-toasts" />
    </div>
  )
}

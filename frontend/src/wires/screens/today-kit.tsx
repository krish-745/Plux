/**
 * Today's engine for /wires round 3. Every Today variant composes these, so every variant carries every feature:
 * the step and its time, the Daily Deck, to-dos of four types, changes, packs, the week with its stop line, exams,
 * continuity, last week, slammed weeks, the comeback, and Plux in the header with its bubble.
 *
 * State lives in one small store, saved to localStorage, so an accepted to-do is still on the plan after a reload.
 * Every action writes a line to the change log, which the toast and "What changed" read.
 */
import { useEffect, useRef, useState, useSyncExternalStore, type CSSProperties, type ReactNode } from 'react'
import { Ico, Plux, TABS } from '../kit'
import {
  ADDON, ALTS, CHANGES, CONTINUITY, DAYS, DECK, EXAMS, GOT_IN_WAY, KIND_WORD, LAPSE, MARKS, NEXT_GAP, NO_DATE, PACKS, RECKON, SKIP_WHY,
  SLAMMED, STUDENT, TIMES, TODAY_IDX, TODOS, TYPE_WORD, WARM, WEEK, WHY_EFFECT, stepFor,
  type DeckCard, type Pack, type Q, type Step, type Tier, type Todo,
} from '../fixtures/today'

const cx = (...c: (string | false | undefined | null)[]) => c.filter(Boolean).join(' ')
export const g = (px: number) => ({ ['--g' as string]: `${px}px` }) as CSSProperties

/* ── the store ───────────────────────────────────────── */
export type Scenario = 'normal' | 'comeback' | 'slammed' | 'exam'
type DeckRes = 'pass' | 'miss' | 'practice' | 'skip' | 'kept' | 'yes' | 'no'
type TodoSt = 'open' | 'accepted' | 'skipped' | 'checking' | 'checked' | 'notyet'
export interface Logged { id: number; what: string; where: string }
interface S {
  scenario: Scenario
  minutes: number
  alt: number | null
  deck: Record<string, DeckRes>
  proofs: number
  days: number[]
  todos: Record<string, { st: TodoSt; reason?: string }>
  own: { id: string; t: string; day: string }[]
  changes: Record<string, 'applied' | 'proposed' | 'approved' | 'declined' | 'undone'>
  packs: Record<Tier, 'shelf' | 'open'>
  cb: { stage: 'warm' | 'why' | 'done'; why?: string }
  load: { cap: number; deck: number; days: number; say: string } | null
  asked: Record<string, string>
  exam205: string | null
  spent: number
  extra: number
  log: Logged[]
  booked: boolean
  seenContinuity: boolean
  session: Step | null
}
const KEY = 'wires-today-v3'
const fresh = (scenario: Scenario = 'normal'): S => ({
  scenario,
  minutes: scenario === 'slammed' ? 5 : NEXT_GAP.minutes >= 30 ? 30 : 10,
  alt: null,
  deck: {},
  proofs: WEEK.proofs,
  days: [...WEEK.days],
  todos: Object.fromEntries(TODOS.map((t) => [t.id, { st: 'open' as TodoSt }])),
  own: [],
  changes: Object.fromEntries(CHANGES.map((c) => [c.id, c.tier])),
  packs: { bronze: 'shelf', silver: 'shelf', gold: 'shelf' },
  cb: { stage: 'warm' },
  load: null,
  asked: {},
  exam205: null,
  spent: 0,
  extra: 0,
  log: [],
  booked: false,
  seenContinuity: false,
  session: null,
})
function load(): S {
  try {
    const raw = window.localStorage.getItem(KEY)
    if (raw) return { ...fresh(), ...(JSON.parse(raw) as Partial<S>), session: null }
  } catch { /* storage blocked: start fresh */ }
  return fresh()
}
let state: S = typeof window === 'undefined' ? fresh() : load()
const subs = new Set<() => void>()
let logId = 1
function set(fn: (s: S) => Partial<S>) {
  state = { ...state, ...fn(state) }
  try { window.localStorage.setItem(KEY, JSON.stringify({ ...state, session: null })) } catch { /* fine */ }
  subs.forEach((f) => f())
}
const note = (s: S, what: string, where: string): Logged[] => [...s.log, { id: Date.now() + logId++, what, where }].slice(-24)
export function useToday() {
  return useSyncExternalStore((f) => (subs.add(f), () => subs.delete(f)), () => state, () => state)
}

/* ── derived ─────────────────────────────────────────── */
export const effMinutes = (s: S) => (s.scenario === 'slammed' ? SLAMMED.min : s.minutes) + s.extra
export function stepOf(s: S): Step {
  if (s.alt !== null) return ALTS[s.alt]!
  if (s.scenario === 'exam') return { id: 'exam', title: 'Revise Scheduling for the CS 210 mid-sem', why: 'Exam week: only revision. The questions that cost the most marks come first.', rule: 'Exam week', card: 'Scheduling', min: Math.min(s.minutes, 10) }
  if (s.scenario === 'comeback' && s.cb.stage !== 'done') return { id: 'warm', title: 'One you know, to warm up', why: 'The first 30 seconds back should be a win.', rule: 'Back after a break', card: WARM.title, min: 2 }
  return stepFor(effMinutes(s), s.load?.cap)
}
/** The deck you're dealt: 5 core cards, 2 optional. A quieter week deals fewer. */
export function deckOf(s: S): { core: DeckCard[]; optional: DeckCard[] } {
  const core = DECK.filter((c) => !c.optional && c.kind !== 'quest')
  const optional = DECK.filter((c) => c.optional || c.kind === 'quest')
  const n = s.scenario === 'exam' ? 2 : s.scenario === 'slammed' ? 2 : s.load ? s.load.deck : core.length
  return { core: core.slice(0, n), optional: s.scenario === 'normal' && !s.load ? optional : [] }
}
export const deckLeft = (s: S) => { const d = deckOf(s); return [...d.core, ...d.optional].filter((c) => !s.deck[c.id]) }
export const proofDays = (s: S) => new Set(s.days).size
export const dayDone = (s: S) => s.spent >= effMinutes(s) && s.spent > 0
export const openTodos = (s: S) => TODOS.filter((t) => (s.todos[t.id]?.st ?? 'open') === 'open')
export const onPlan = (s: S) => [
  ...TODOS.filter((t) => ['accepted', 'checking', 'notyet', 'checked'].includes(s.todos[t.id]?.st ?? '')).map((t) => ({ id: t.id, t: t.t, day: t.day, st: s.todos[t.id]!.st })),
  ...s.own.map((o) => ({ id: o.id, t: o.t, day: o.day, st: 'accepted' as TodoSt })),
]
export const pendingChanges = (s: S) => CHANGES.filter((c) => s.changes[c.id] === 'proposed')
export const continuity = (s: S) => CONTINUITY[s.scenario]

/* ── actions ─────────────────────────────────────────── */
export const act = {
  scenario(sc: Scenario) { set(() => ({ ...fresh(sc), log: [] })) },
  reset() { set((s) => ({ ...fresh(s.scenario) })) },
  minutes(m: number) { set(() => ({ minutes: m, alt: null })) },
  alt(i: number | null) { set(() => ({ alt: i })) },
  slammed(on: boolean) {
    set((s) => ({ scenario: on ? 'slammed' : 'normal', log: note(s, on ? `Slammed week: today is ${SLAMMED.min} minutes. ${SLAMMED.slips.join('; ')}.` : 'Back to a normal week', 'Today') }))
  },
  start(step: Step) { set(() => ({ session: step })) },
  finish() {
    set((s) => {
      const st = s.session
      if (!st) return {}
      const proved = st.id !== 'warm'
      return { session: null, spent: s.spent + st.min, proofs: s.proofs + (proved ? 1 : 0), days: proved && !s.days.includes(TODAY_IDX) ? [...s.days, TODAY_IDX] : s.days, log: note(s, `${st.title}: done, ${st.min} min${proved ? '. One proof logged' : ''}`, 'Board') }
    })
  },
  cancel() { set(() => ({ session: null })) },
  keepGoing() { set((s) => ({ extra: s.extra + 10, log: note(s, 'Kept going: 10 more minutes today', 'Today') })) },
  answer(card: DeckCard, pick: string, sure: boolean) {
    set((s) => {
      const right = card.q?.right === pick
      if (card.retry) return { deck: { ...s.deck, [card.id]: 'practice' }, log: note(s, `${card.title}: ${right ? 'right' : 'missed'}. Practice only, no proof logged`, 'Daily deck') }
      const res: DeckRes = right ? 'pass' : 'miss'
      return {
        deck: { ...s.deck, [card.id]: res },
        proofs: s.proofs + (right && sure ? 1 : 0),
        days: right && sure && !s.days.includes(TODAY_IDX) ? [...s.days, TODAY_IDX] : s.days,
        log: note(s, right ? (sure ? `${card.title}: proof logged` : `${card.title}: right, but a guess. No proof yet`) : `${card.title}: missed. It comes back first next time`, 'Daily deck'),
      }
    })
  },
  teach(card: DeckCard, text: string) {
    const ok = text.trim().split(/\s+/).length >= 8
    set((s) => ({ deck: { ...s.deck, [card.id]: ok ? 'pass' : 'miss' }, proofs: s.proofs + (ok ? 1 : 0), log: note(s, ok ? `${card.title}: taught back. Now In progress` : `${card.title}: too short to count. Eight words or more`, 'Daily deck') }))
    return ok
  },
  deckMark(card: DeckCard, res: DeckRes, what: string) { set((s) => ({ deck: { ...s.deck, [card.id]: res }, log: note(s, what, 'Daily deck') })) },
  accept(t: Todo) { set((s) => ({ todos: { ...s.todos, [t.id]: { st: 'accepted' } }, log: note(s, `Added to your plan: ${t.t}, ${t.day}`, 'Plan · This week') })) },
  didIt(t: Todo) { set((s) => ({ todos: { ...s.todos, [t.id]: { st: 'checking' } } })) },
  checked(t: Todo, ok: boolean) {
    set((s) => ({
      todos: { ...s.todos, [t.id]: { st: ok ? 'checked' : 'notyet' } },
      proofs: s.proofs + (ok && t.qs ? 1 : 0),
      log: note(s, ok ? (t.qs ? `${t.t}: checked. A proof on ${t.path?.at(-1)}` : `${t.t}: kept as a memory`) : `${t.t}: not yet. It stays on your plan, the card is unchanged`, 'Plan · This week'),
    }))
  },
  skip(t: Todo, reason: string) { set((s) => ({ todos: { ...s.todos, [t.id]: { st: 'skipped', reason } }, log: note(s, `Skipped “${t.t}”. Noted as a preference: ${reason.toLowerCase()}`, 'You · What Plux knows') })) },
  addOwn(t: string) { set((s) => ({ own: [...s.own, { id: `own-${s.own.length}`, t, day: 'Today' }], log: note(s, `Added to your plan: ${t}, today`, 'Plan · This week') })) },
  change(id: string, to: 'approved' | 'declined' | 'undone' | 'applied') {
    const c = CHANGES.find((x) => x.id === id)!
    const word = { approved: 'Approved', declined: 'Declined', undone: 'Undone', applied: 'Put back' }[to]
    set((s) => ({ changes: { ...s.changes, [id]: to }, log: note(s, `${word}: ${c.what.replace(/\?$/, '')}`, 'Plan') }))
  },
  openPack(p: Pack) { set((s) => ({ packs: { ...s.packs, [p.tier]: 'open' }, log: note(s, `${p.word} pack opened: ${p.contents.join(', ')}. It opens on ${p.opensOn}`, 'Packs') })) },
  warm(pick: string) {
    const ok = pick === WARM.q.right
    set((s) => ({ cb: { stage: 'why' }, proofs: s.proofs + (ok ? 1 : 0), days: ok && !s.days.includes(TODAY_IDX) ? [...s.days, TODAY_IDX] : s.days, log: note(s, ok ? 'Warm-up: right. Welcome back, that’s a proof' : 'Warm-up: missed. No harm, it comes back tomorrow', 'Comeback') }))
  },
  why(reason: string | null) {
    const e = reason ? WHY_EFFECT[reason]! : WHY_EFFECT.Other!
    set((s) => ({
      cb: { stage: 'done', why: reason ?? undefined },
      load: { cap: e.cap, deck: e.deck, days: e.days, say: e.say },
      minutes: Math.min(s.minutes, e.cap),
      log: note(s, reason ? `${reason}: ${e.say}` : `No answer, that’s fine. ${e.say}`, 'Today · Plan'),
    }))
  },
  ask(id: string, answer: string) {
    set((s) => {
      const asked = { ...s.asked, [id]: answer }
      if (id === 'shape') {
        if (answer.includes('slammed')) return { asked, scenario: 'slammed', log: note(s, `Slammed week: today is ${SLAMMED.min} minutes. ${SLAMMED.slips[0]}`, 'Today') }
        const m = answer.includes('30') ? 30 : answer.includes('10') ? 10 : 5
        return { asked, minutes: m, alt: null, log: note(s, `Tonight is ${m} minutes. Your step is now “${stepFor(m, s.load?.cap).title}”`, 'Today') }
      }
      if (id === 'exam') return { asked, exam205: answer === 'Don’t know yet' ? null : answer, log: note(s, answer === 'Don’t know yet' ? 'CS 205 exam date: not known. I won’t ask again; add it on Plan' : `CS 205 exam: ${answer}. Countdown added`, 'Plan · Exams') }
      if (id === 'outside') return { asked, log: note(s, answer === 'Nothing this week' ? 'Nothing outside this week. Noted' : `Kept as a memory: ${answer}`, 'You · What Plux knows') }
      if (id === 'marks') return { asked, log: note(s, `${MARKS.course}: ${answer} of ${MARKS.of}. A mark alone doesn’t prove a card; it moves Heaps to In progress`, 'Plan · Exams') }
      return { asked }
    })
  },
  door(pick: string) {
    const c = DECK[0]!
    set((s) => ({ asked: { ...s.asked, door: pick }, deck: { ...s.deck, [c.id]: 'practice' }, log: note(s, `${c.title}: ${pick === c.q!.right ? 'right' : 'missed'}. Practice only, no proof logged`, 'Daily deck') }))
  },
  book() {
    try {
      const ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'BEGIN:VEVENT', 'SUMMARY:Funda: 10 minutes', 'DTSTART:20261202T150000Z', 'DURATION:PT10M', 'END:VEVENT', 'END:VCALENDAR'].join('\r\n')
      const a = document.createElement('a')
      a.href = URL.createObjectURL(new Blob([ics], { type: 'text/calendar' }))
      a.download = 'funda-next.ics'
      a.click()
    } catch { /* fine */ }
    set((s) => ({ booked: true, log: note(s, 'Next: tomorrow after dinner, 10 minutes. Calendar file saved', 'Calendar') }))
  },
  seen() { set(() => ({ seenContinuity: true })) },
}

/* ── Plux's questions, asked in the bubble, one at a time ── */
export interface BubbleQ { id: string; ask: string; why: string; options: string[]; input?: 'text' | 'number'; run: (a: string) => void }
export function questions(s: S): BubbleQ[] {
  const out: BubbleQ[] = []
  if (s.scenario === 'comeback' && s.cb.stage === 'why') out.push({ id: 'why', ask: 'What got in the way?', why: 'Asked once. Your answer changes the next few days.', options: [...GOT_IN_WAY], run: (a) => act.why(a) })
  if (!s.asked.shape && s.scenario === 'normal') out.push({ id: 'shape', ask: 'What’s tonight like?', why: 'It sets tonight’s step.', options: ['A free evening, 30 min', 'A gap, 10 min', 'Just 5 minutes', 'This week is slammed'], run: (a) => act.ask('shape', a) })
  if (!s.asked.door && s.scenario !== 'comeback') out.push({ id: 'door', ask: DECK[0]!.q!.ask, why: 'One question, already loaded. Practice, so nothing is lost if you miss.', options: DECK[0]!.q!.options, run: (a) => act.door(a) })
  if (s.scenario === 'exam' && !s.asked.marks) out.push({ id: 'marks', ask: `Got your ${MARKS.course} marks?`, why: `Out of ${MARKS.of}. Marks are evidence too.`, options: [], input: 'number', run: (a) => act.ask('marks', a) })
  if (!s.asked.exam) out.push({ id: 'exam', ask: `When is the ${NO_DATE.course} exam?`, why: 'It has no date yet. I only count down to real dates.', options: NO_DATE.options, run: (a) => act.ask('exam', a) })
  if (!s.asked.outside) out.push({ id: 'outside', ask: 'Anything outside the app this week?', why: 'A club round, a lecture, a talk. It goes into what I know about you.', options: ['Nothing this week'], input: 'text', run: (a) => act.ask('outside', a) })
  return out
}
function statusLine(s: S) {
  if (s.session) return `With you on ${s.session.card}`
  const last = s.log.at(-1)
  if (last) return last.what.length > 44 ? `${last.what.slice(0, 42)}…` : last.what
  if (s.scenario === 'comeback') return 'Welcome back. Warm-up loaded'
  return `Dealt ${deckOf(s).core.length} cards for tonight`
}

/** Plux top-left with its bubble. Collapsed it's a dot and a status; a waiting question shows as a count. Click opens
 *  the question, anchored to Plux. Answers apply at once and say what changed. "Not now" moves on. */
export function PluxBubble({ open: forceOpen }: { open?: boolean }) {
  const s = useToday()
  const qs = questions(s).filter((q) => s.asked[q.id] !== 'later')
  const [open, setOpen] = useState(!!forceOpen)
  const [said, setSaid] = useState<string | null>(null)
  const [val, setVal] = useState('')
  const ref = useRef<HTMLDivElement>(null)
  const q = qs[0]
  useEffect(() => {
    const off = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false) }
    window.addEventListener('pointerdown', off)
    return () => window.removeEventListener('pointerdown', off)
  }, [])
  function answer(a: string) {
    if (!q) return
    q.run(a)
    setVal('')
    setSaid(state.log.at(-1)?.what ?? 'Done')
    window.setTimeout(() => setSaid(null), 2200)
  }
  return (
    <div className="td3-pb" ref={ref} data-open={open ? '' : undefined}>
      <button className="td3-pb-face" aria-label="Plux" onClick={() => setOpen((o) => !o)}>
        <Plux size={34} />
        {qs.length > 0 && <span className="td3-pb-dot" aria-hidden />}
      </button>
      <button className="td3-pb-pill" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
        <span className="td3-pb-status">{said ? 'Done' : s.session ? 'Working' : qs.length ? 'One quick question' : statusLine(s)}</span>
        {qs.length > 0 && <span className="td3-pb-n num">{qs.length}</span>}
      </button>
      {open && (
        <div className="td3-pb-pop" role="dialog" aria-label="Plux">
          {said ? (
            <div className="col" style={g(6)}>
              <span className="c">What changed</span>
              <p className="s">{said}</p>
            </div>
          ) : q ? (
            <div className="col" style={g(12)}>
              <div className="row between"><span className="c">{q.why}</span><span className="c num">1 of {qs.length}</span></div>
              <p className="h3">{q.ask}</p>
              {q.input && (
                <form className="row" style={g(6)} onSubmit={(e) => { e.preventDefault(); if (val.trim()) answer(val.trim()) }}>
                  <input className="td3-pb-input grow" type={q.input} min={0} max={MARKS.of} value={val} onChange={(e) => setVal(e.target.value)} placeholder={q.input === 'number' ? `0 to ${MARKS.of}` : 'Two words is enough'} />
                  <button className="btn sec sm" type="submit">Save</button>
                </form>
              )}
              <div className="row wrap" style={g(6)}>{q.options.map((o) => <button key={o} className="chip line" onClick={() => answer(o)}>{o}</button>)}</div>
              <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => act.ask(q.id, 'later')}>Not now</button>
            </div>
          ) : (
            <div className="col" style={g(8)}>
              <span className="c">Nothing to ask. Lately:</span>
              {s.log.slice(-3).reverse().map((l) => <p key={l.id} className="s">{l.what} <span className="faint">· {l.where}</span></p>)}
              {!s.log.length && <p className="s soft">I dealt tonight’s deck and kept your plan as it was.</p>}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

/** The header every Today variant uses: Plux and its bubble on the left, the icon pill in the middle, `right` is the
 *  variant's own. */
export function TodayHead({ right }: { right?: ReactNode }) {
  return (
    <header className="fr-top td3-head">
      <PluxBubble />
      <nav className="tabs-pill">{TABS.map((t) => <button key={t} aria-label={t} data-on={t === 'Today' ? '' : undefined}><Ico /></button>)}</nav>
      <span className="grow" />
      {right}
    </header>
  )
}

/* ── small objects every variant uses ─────────────────── */
export function TimePick() {
  const s = useToday()
  const [other, setOther] = useState(false)
  if (s.scenario === 'slammed') return <span className="c">Slammed week: {SLAMMED.min} minutes a day</span>
  return (
    <div className="col" style={g(6)}>
      <div className="row" role="radiogroup" aria-label="How long have you got?" style={g(4)}>
        {TIMES.map((t) => <button key={t} role="radio" aria-checked={s.minutes === t && !other} className="chip" data-on={s.minutes === t && !other ? '' : undefined} disabled={!!s.load && t > s.load.cap} onClick={() => (setOther(false), act.minutes(t))}>{t} min</button>)}
        {other ? <input className="td3-pb-input" style={{ width: 84 }} type="number" min={1} max={120} autoFocus defaultValue={15} onChange={(e) => act.minutes(Math.max(1, Number(e.target.value) || 1))} aria-label="Minutes you have" /> : <button className="chip line" onClick={() => setOther(true)}>Other</button>}
      </div>
      <span className="c">{s.load ? `Capped at ${s.load.cap} min for ${s.load.days} days, as promised` : `Next gap: ${NEXT_GAP.minutes} min, at ${NEXT_GAP.at}`}{s.extra ? ` · +${s.extra} min kept going` : ''}</span>
    </div>
  )
}

export function WhyThis({ step }: { step: Step }) {
  return <span className="td3-why"><Ico round /> Why this: {step.rule}</span>
}

/** Something else, the add-on and back-to-my-step (HOME-01). */
export function Else() {
  const s = useToday()
  const [offer, setOffer] = useState(false)
  if (s.scenario === 'comeback' && s.cb.stage !== 'done') return null
  return (
    <div className="row wrap" style={g(6)}>
      {offer ? ALTS.map((a, i) => <button key={a.id} className="chip line" onClick={() => (act.alt(i), setOffer(false))}>{a.title} · {a.rule}</button>)
        : <>
          {effMinutes(s) >= 30 && s.alt === null && <button className="btn txt" onClick={() => act.start({ ...stepFor(5), id: 'addon', title: ADDON.t, min: ADDON.min })}>+ {ADDON.t}, {ADDON.min} min</button>}
          <button className="btn txt" onClick={() => setOffer(true)}>{s.alt === null ? 'Something else' : 'Show me other options'}</button>
          {s.alt !== null && <button className="btn txt" onClick={() => act.alt(null)}>Back to my step</button>}
          <button className="btn txt" onClick={() => act.slammed(s.scenario !== 'slammed')}>{s.scenario === 'slammed' ? 'Not slammed any more' : 'Slammed this week?'}</button>
        </>}
    </div>
  )
}

/** The answer face of a deck card: recall and recap ask with a "sure?" toggle, teach takes two lines, insider cites,
 *  quest accepts with its deadline, check-in asks if it happened. Practice cards say they log nothing. */
export function DeckPlay({ card, onNext }: { card: DeckCard; onNext?: () => void }) {
  const s = useToday()
  const [sure, setSure] = useState(true)
  const [text, setText] = useState('')
  const res = s.deck[card.id]
  const done = (r: ReactNode) => (
    <div className="col" style={g(8)}>
      <p className="s">{r}</p>
      {onNext && <button className="btn sec sm" style={{ alignSelf: 'flex-start' }} onClick={onNext}>Next card</button>}
    </div>
  )
  if (res) {
    const last = s.log.filter((l) => l.where === 'Daily deck').at(-1)
    return done(res === 'skip' ? 'Skipped. It may come back another day.' : last?.what ?? 'Done.')
  }
  if (card.q) return (
    <div className="col" style={g(10)}>
      <p className="h3">{card.q.ask}</p>
      <div className="row wrap" style={g(6)}>{card.q.options.map((o) => <button key={o} className="chip line" onClick={() => act.answer(card, o, sure)}>{o}</button>)}</div>
      {!card.retry && <label className="c row" style={g(6)}><input type="checkbox" checked={sure} onChange={(e) => setSure(e.target.checked)} /> I’m sure (a guess never proves a card)</label>}
      {card.retry && <span className="c">Practice: a saved mistake, asked again. It logs no proof.</span>}
      <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => act.deckMark(card, 'skip', `${card.title}: skipped`)}>Skip</button>
    </div>
  )
  if (card.kind === 'teach') return (
    <form className="col" style={g(8)} onSubmit={(e) => { e.preventDefault(); act.teach(card, text) }}>
      <textarea className="td3-pb-input" rows={3} value={text} onChange={(e) => setText(e.target.value)} placeholder="A hash table turns a key into…" />
      <div className="row" style={g(6)}><button className="btn sec sm" type="submit" disabled={!text.trim()}>Check it</button><span className="c">Eight words or more, in your own words</span></div>
    </form>
  )
  if (card.kind === 'insider') return (
    <div className="col" style={g(8)}>
      <span className="c">Source: {card.source}</span>
      <div className="row" style={g(6)}><button className="btn sec sm" onClick={() => act.deckMark(card, 'kept', `Kept to your notebook: ${card.title}`)}>Keep</button><button className="btn txt" onClick={() => act.deckMark(card, 'skip', `${card.title}: skipped`)}>Got it</button></div>
    </div>
  )
  if (card.kind === 'quest') return (
    <div className="col" style={g(8)}>
      <span className="c">{card.due}. A real deadline, so it’s optional.</span>
      <div className="row" style={g(6)}><button className="btn sec sm" onClick={() => act.deckMark(card, 'yes', `Quest taken: ${card.title}. It’s on your plan, ${card.due}`)}>Take the quest</button><button className="btn txt" onClick={() => act.deckMark(card, 'no', `Quest declined: ${card.title}`)}>Not this one</button></div>
    </div>
  )
  return (
    <div className="col" style={g(8)}>
      <div className="row" style={g(6)}>
        <button className="btn sec sm" onClick={() => act.deckMark(card, 'yes', 'Watched lecture 5. Ticked isn’t tested: the 2-minute check is on your to-dos')}>Yes, watched it</button>
        <button className="btn txt" onClick={() => act.deckMark(card, 'no', 'Not yet watched. It stays on your plan for tomorrow')}>Not yet</button>
      </div>
    </div>
  )
}
export const kindWord = (c: DeckCard) => (c.retry ? 'Saved mistake' : KIND_WORD[c.kind])

/** A to-do and its whole loop: accept (onto the plan), did it (opens the return check, never passes early), skip with
 *  a reason (a preference Plux keeps). */
export function TodoBody({ t, dense }: { t: Todo; dense?: boolean }) {
  const s = useToday()
  const st = s.todos[t.id]?.st ?? 'open'
  const [skipping, setSkipping] = useState(false)
  return (
    <div className="col" style={g(dense ? 6 : 8)}>
      <div className="row" style={g(6)}><span className="tag">{TYPE_WORD[t.type]}</span><span className="tag">{t.kind}</span><span className="c grow">{t.when}</span></div>
      <p className={dense ? 's' : 'h3'}>{t.t}</p>
      {!dense && <span className="c">{t.where} · {t.source}</span>}
      {!dense && t.path && <span className="c">{t.path.join(' → ')}</span>}
      <span className="c">How it comes back: {t.check}</span>
      {st === 'open' && !skipping && (
        <div className="row" style={g(6)}>
          <button className="btn sec sm" onClick={() => act.accept(t)}>Add to my plan</button>
          <button className="btn txt" onClick={() => setSkipping(true)}>Skip</button>
        </div>
      )}
      {skipping && st === 'open' && <div className="row wrap" style={g(4)}>{SKIP_WHY.map((w) => <button key={w} className="chip line" onClick={() => act.skip(t, w)}>{w}</button>)}</div>}
      {st === 'accepted' && <div className="row" style={g(6)}><span className="c grow">On your plan, {t.day}</span><button className="btn sec sm" onClick={() => act.didIt(t)}>Did it</button></div>}
      {st === 'checking' && <ReturnCheck t={t} />}
      {st === 'notyet' && <div className="row" style={g(6)}><span className="c grow">Not yet passed. Still on your plan.</span><button className="btn sec sm" onClick={() => act.didIt(t)}>Check again</button></div>}
      {st === 'checked' && <span className="c">Checked{t.qs ? `: a proof on ${t.path?.at(-1)}` : ': kept as a memory'}.</span>}
      {st === 'skipped' && <span className="c">Skipped: {s.todos[t.id]?.reason}. Plux keeps that as a preference.</span>}
    </div>
  )
}
function ReturnCheck({ t }: { t: Todo }) {
  const [i, setI] = useState(0)
  const [right, setRight] = useState(0)
  const [text, setText] = useState('')
  if (!t.qs) return (
    <form className="col td3-check" style={g(6)} onSubmit={(e) => { e.preventDefault(); act.checked(t, text.trim().split(/\s+/).length >= 6) }}>
      <span className="c">The return check: {t.check}. Not passed until you send it.</span>
      <textarea className="td3-pb-input" rows={2} value={text} onChange={(e) => setText(e.target.value)} placeholder="They asked…" />
      <button className="btn sec sm" style={{ alignSelf: 'flex-start' }} type="submit" disabled={!text.trim()}>Send</button>
    </form>
  )
  const q = t.qs[i]!
  return (
    <div className="col td3-check" style={g(6)}>
      <span className="c num">Return check, {i + 1} of {t.qs.length}. Not passed until it’s done.</span>
      <p className="s">{q.ask}</p>
      <div className="row wrap" style={g(4)}>
        {q.options.map((o) => <button key={o} className="chip line" onClick={() => {
          const r = right + (o === q.right ? 1 : 0)
          if (i + 1 < t.qs!.length) { setRight(r); setI(i + 1) } else act.checked(t, r === t.qs!.length)
        }}>{o}</button>)}
      </div>
    </div>
  )
}

/** Quick capture: your own to-do, straight onto today's plan. */
export function AddOwn() {
  const [v, setV] = useState('')
  return (
    <form className="row td3-add" style={g(6)} onSubmit={(e) => { e.preventDefault(); if (v.trim()) { act.addOwn(v.trim()); setV('') } }}>
      <input className="td3-pb-input grow" value={v} onChange={(e) => setV(e.target.value)} placeholder="Add your own to-do" aria-label="Add your own to-do" />
      <button className="btn sec sm" type="submit" disabled={!v.trim()}>Add</button>
    </form>
  )
}

export function PlanStrip() {
  const s = useToday()
  const items = onPlan(s)
  return (
    <div className="col" style={g(6)}>
      <span className="c">On your plan this week{items.length ? '' : ': nothing added yet'}</span>
      {items.map((p) => {
        const t = TODOS.find((x) => x.id === p.id)
        return (
          <div key={p.id} className="col td3-planrow" style={g(6)}>
            <div className="row" style={g(8)}>
              <span className="tag">{p.day}</span>
              <span className="s grow">{p.t}</span>
              {t && p.st === 'accepted' && <button className="btn sec sm" onClick={() => act.didIt(t)}>Did it</button>}
              {t && p.st === 'notyet' && <button className="btn sec sm" onClick={() => act.didIt(t)}>Check again</button>}
              {p.st === 'checked' && <span className="c">Checked</span>}
              {!t && <span className="c">Yours</span>}
            </div>
            {t && p.st === 'checking' && <ReturnCheck t={t} />}
            {t && p.st === 'notyet' && <span className="c">Not passed yet. It stays on your plan; the card is unchanged.</span>}
          </div>
        )
      })}
    </div>
  )
}

export function ChangeBody({ id, dense }: { id: string; dense?: boolean }) {
  const s = useToday()
  const c = CHANGES.find((x) => x.id === id)!
  const st = s.changes[id]
  if (dense) return (
    <div className="col" style={g(4)} title={`${c.why} (${c.source})`}>
      <span className="c">{c.tier === 'proposed' ? 'Plux asks' : 'Plux changed'}</span>
      <b className="s">{c.what}</b>
      {st === 'applied' && <button className="btn txt" style={{ paddingLeft: 0, alignSelf: 'flex-start' }} onClick={() => act.change(id, 'undone')}>Undo</button>}
      {st === 'undone' && <button className="btn txt" style={{ paddingLeft: 0, alignSelf: 'flex-start' }} onClick={() => act.change(id, 'applied')}>Undone · put back</button>}
    </div>
  )
  return (
    <div className="col" style={g(6)}>
      <span className="c">{c.tier === 'proposed' ? 'Plux asks' : 'Plux did this'} · {c.source}</span>
      <p className="h3">{c.what}</p>
      <p className="s soft">{c.why}</p>
      <div className="row" style={g(6)}>
        {st === 'proposed' && <><button className="btn sec sm" onClick={() => act.change(id, 'approved')}>Yes, add it</button><button className="btn txt" onClick={() => act.change(id, 'declined')}>Not this</button></>}
        {st === 'applied' && <><span className="c grow">Applied</span><button className="btn txt" onClick={() => act.change(id, 'undone')}>Undo</button></>}
        {st === 'undone' && <><span className="c grow">Undone</span><button className="btn txt" onClick={() => act.change(id, 'applied')}>Put it back</button></>}
        {st === 'approved' && <span className="c">Approved. On your plan from next Thursday.</span>}
        {st === 'declined' && <span className="c">Declined. Plux won’t ask again this month.</span>}
      </div>
    </div>
  )
}

export function PackObj({ p, flat }: { p: Pack; flat?: boolean }) {
  const s = useToday()
  const ready = p.have >= p.need
  const opened = s.packs[p.tier] === 'open'
  return (
    <div className={cx('td3-pack', flat && 'flat')} data-tier={p.tier} data-ready={ready && !opened ? '' : undefined}>
      <div className="row between"><b className="s">{p.word}</b><span className="c num">{opened ? 'Opened' : ready ? 'Ready' : `${p.have} of ${p.need} proof-days`}</span></div>
      {!ready && <div className="bar" style={{ marginTop: 6 }}><i style={{ width: `${(p.have / p.need) * 100}%` }} /></div>}
      <span className="c">{ready ? (opened ? `Opened on ${p.opensOn}` : 'Charged yesterday') : `${p.every} · ${p.daysLeft} days left`}</span>
      <ul className="td3-contents">{p.contents.map((c) => <li key={c} className="c">{c}</li>)}</ul>
      {ready && !opened && <button className="btn pri sm" onClick={() => act.openPack(p)}>Open it</button>}
    </div>
  )
}

/** The week: proof-days against your own target, and the day's stop line. */
export function WeekDots({ labels = true }: { labels?: boolean }) {
  const s = useToday()
  return (
    <div className="col" style={g(6)}>
      <div className="row" style={g(6)}>
        {DAYS.map((d, i) => <span key={d} className="td3-day" data-on={s.days.includes(i) ? '' : undefined} data-today={i === TODAY_IDX ? '' : undefined}>{labels && <i className="c">{d[0]}</i>}</span>)}
      </div>
      <span className="c num">{proofDays(s)} of {WEEK.target} proof-days · {s.proofs} proofs this week</span>
    </div>
  )
}
export function StopLine() {
  const s = useToday()
  const m = effMinutes(s)
  const pct = Math.min(100, (s.spent / m) * 100)
  return (
    <div className="col" style={g(4)}>
      <div className="td3-stop"><i style={{ width: `${pct}%` }} /><b style={{ left: '100%' }} /></div>
      <span className="c num">{s.spent} of {m} min today · the line is where Plux stops asking</span>
    </div>
  )
}
export function StopDay() {
  const s = useToday()
  return (
    <div className="col" style={g(12)}>
      <h1 className="d2">That’s today.</h1>
      <p className="b soft">{effMinutes(s)} minutes, {s.proofs} proofs this week. Nothing else is waiting on you tonight.</p>
      <WeekDots />
      <div className="row" style={g(8)}>
        <button className="btn sec" onClick={act.book}>{s.booked ? 'Saved: tomorrow after dinner' : 'Next: after dinner, 10 minutes?'}</button>
        <button className="btn txt" onClick={act.keepGoing}>Keep going</button>
      </div>
    </div>
  )
}

export function ExamChips() {
  const s = useToday()
  return (
    <span className="row" style={g(6)}>
      {EXAMS.slice(0, 1).map((e) => <span key={e.id} className="chip td3-exam" title={`${e.course} ${e.what}, ${e.when}`}><b className="num">{e.inDays}d</b> {e.course} quiz</span>)}
      {s.exam205 && <span className="chip td3-exam"><b>{s.exam205.split(' ').slice(0, 2).join(' ')}</b> CS 205</span>}
    </span>
  )
}
export function ExamList() {
  const s = useToday()
  return (
    <div className="col" style={g(6)}>
      {EXAMS.map((e) => <div key={e.id} className="row" style={g(8)}><b className="num td3-big">{e.inDays}</b><span className="col" style={g(0)}><span className="s">{e.course} · {e.what}</span><span className="c">{e.when}, in {e.inDays} days</span></span></div>)}
      <span className="c">{s.exam205 ? `CS 205 exam: ${s.exam205}` : 'CS 205 has no date yet. Plux asks once, in its bubble.'}</span>
    </div>
  )
}

export function Continuity() {
  const s = useToday()
  if (s.seenContinuity) return null
  return <p className="s soft td3-cont" onClick={act.seen}>{continuity(s)}</p>
}

export function Reckoning({ open: start }: { open?: boolean }) {
  const [open, setOpen] = useState(!!start)
  return (
    <div className="col" style={g(10)}>
      <button className="row between" onClick={() => setOpen((o) => !o)} aria-expanded={open}><span className="h3">Last week</span><span className="c">{open ? 'Close' : `${RECKON.proven} proven of ${RECKON.planned} planned`}</span></button>
      {open && (
        <div className="col" style={g(10)}>
          <div className="row" style={g(6)}>{RECKON.days.map((d, i) => <span key={i} className="td3-day" data-on={d === 'proof' ? '' : undefined}><i className="c">{DAYS[i]![0]}</i></span>)}</div>
          <span className="s">Planned {RECKON.planned}, proven {RECKON.proven}. {RECKON.provenCards.join(', ')} became Proven.</span>
          <span className="s">Changed: {RECKON.changed.join('; ')}</span>
          <span className="s soft">One pattern: {RECKON.pattern}</span>
          <span className="c">Anything outside? Plux asks in its bubble.</span>
        </div>
      )}
    </div>
  )
}

/** The comeback (CMB-01..03): warm-up on a proven card, then "what got in the way?" in the bubble, then a smaller Today. */
export function Comeback() {
  const s = useToday()
  if (s.scenario !== 'comeback') return null
  if (s.cb.stage === 'warm') return (
    <div className="col" style={g(10)}>
      <span className="c">Back after {LAPSE.gap} days. Your line is {LAPSE.line}, so this is a comeback, not a fresh start.</span>
      <p className="h2">{WARM.q.ask}</p>
      <div className="row wrap" style={g(6)}>{WARM.q.options.map((o) => <button key={o} className="chip line" onClick={() => act.warm(o)}>{o}</button>)}</div>
    </div>
  )
  if (s.cb.stage === 'why') return <p className="s soft">Warm-up done. Plux has one question, top left, and it’s optional.</p>
  return <p className="s soft">Since you’re back: {s.load?.say}</p>
}
export function ComebackSkip() {
  const s = useToday()
  if (s.scenario !== 'comeback' || s.cb.stage !== 'why') return null
  return <button className="btn txt" onClick={() => act.why(null)}>Skip the question</button>
}

export function Journeys() {
  return (
    <div className="col" style={g(8)}>
      {STUDENT.journeys.map((j) => (
        <div key={j.id} className="row" style={g(10)}>
          <span className="td3-ring" style={{ ['--v' as string]: j.v }} />
          <span className="col" style={g(0)}><span className="s">{j.t}, {j.v}%</span><span className="c">{j.line}</span></span>
        </div>
      ))}
      <span className="c">{STUDENT.unlock}</span>
      <span className="c">{STUDENT.checkpoint.t}: {STUDENT.checkpoint.s}</span>
    </div>
  )
}

/** What changed: the log, newest first. Every action in every variant lands here. */
export function ChangeLog({ n = 6 }: { n?: number }) {
  const s = useToday()
  return (
    <div className="col" style={g(6)}>
      {s.log.length === 0 && <span className="c">Nothing yet tonight. Everything you do here shows up in this list.</span>}
      {s.log.slice(-n).reverse().map((l) => <div key={l.id} className="row td3-logrow" style={g(8)}><span className="s grow">{l.what}</span><span className="c">{l.where}</span></div>)}
    </div>
  )
}
/** A toast for the newest change: where it landed. */
export function Toast() {
  const s = useToday()
  const last = s.log.at(-1)
  const [shown, setShown] = useState<number | null>(null)
  useEffect(() => {
    if (!last) return
    setShown(last.id)
    const t = window.setTimeout(() => setShown(null), 3200)
    return () => clearTimeout(t)
  }, [last?.id])
  if (!last || shown !== last.id) return null
  return <div className="td3-toast" role="status"><span className="s">{last.what}</span><span className="c">→ {last.where}</span></div>
}

/** Start opens the Board (a stand-in here). Finishing spends the minutes and logs a proof. */
export function Session() {
  const s = useToday()
  if (!s.session) return null
  return (
    <div className="td3-session" role="dialog" aria-label="Board">
      <div className="col" style={g(16)}>
        <span className="c">The Board opens here, on {s.session.card}. This is a stand-in.</span>
        <h2 className="d2">{s.session.title}</h2>
        <div className="row" style={g(8)}><button className="btn pri lg" onClick={act.finish}>Finish ({s.session.min} min)</button><button className="btn txt" onClick={act.cancel}>Back to Today</button></div>
      </div>
    </div>
  )
}

/** Lab-only: switch the scenario to see the comeback, slammed and exam weeks, and reset what's saved. */
export function ScenarioBar() {
  const s = useToday()
  const sc: [Scenario, string][] = [['normal', 'Normal'], ['comeback', 'Back after 9 days'], ['slammed', 'Slammed week'], ['exam', 'Exam week']]
  return (
    <nav className="td3-lab" aria-label="Scenario">
      {sc.map(([k, w]) => <button key={k} data-on={s.scenario === k ? '' : undefined} onClick={() => act.scenario(k)}>{w}</button>)}
      <i />
      <button onClick={act.reset}>Reset</button>
    </nav>
  )
}

/** Every Today variant renders this around itself: the head, the toast, the session and the lab bar. */
export function TodayShell({ right, children, className }: { right?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <div className={cx('td3', className)}>
      <TodayHead right={right} />
      {children}
      <Toast />
      <Session />
      <ScenarioBar />
    </div>
  )
}

export { CHANGES, DECK, EXAMS, PACKS, RECKON, STUDENT, TODOS, DAYS, TODAY_IDX, WEEK, SLAMMED, NEXT_GAP }
export type { Q }

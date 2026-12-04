/**
 * Today on /mvp, the rules (NAV-07, `03d` §1 and §2, `04b` Part B). All code, no model.
 *
 *   The Daily Deck (DLY-01 to DLY-09): 3 to 5 cards, seeded by student and day, so the same state gives the same deck.
 *   The week (ECO-04): proof-days against a target of 4, the one number Today shows is proofs this week.
 *   To-dos (TODO-01 to TODO-04): at most 3 open, proposed never forced, each with its why and how it's checked.
 *   The comeback (CMB-01 to CMB-03): a warm-up on a proven card, an optional "what got in the way?", a smaller Today.
 */
import { proxy } from 'valtio/vanilla'
import { activeSkills, goalName, journey, persona, setProof, testable, type PersonaId, type Skill } from '@/base/journey'
import { classOn, phaseOn, MIDSEM } from './calendar'
import { TEST_OUT, type Question } from './checks'
import { mistakeFor } from './notebook'
import { record } from './evidence'
import { dayLabel, log } from './log'

/* ── the week ─────────────────────────────────────────── */
export const WEEK_TARGET = 4
/** ECO-04: the week target is the student's, 2 to 7 proof-days, set in onboarding (WHEN-01) or on You. */
export const TARGET_MIN = 2
export const TARGET_MAX = 7
/** Sample history: two proof-days and five proofs so far this week. `pass()` adds to it. */
export const week = proxy({ days: [-3, -1] as number[], proofs: 5, target: WEEK_TARGET })
export const setTarget = (n: number) => (week.target = Math.min(TARGET_MAX, Math.max(TARGET_MIN, Math.round(n))))
export const proofDays = () => new Set(week.days).size
export function pass() {
  week.proofs += 1
  if (!week.days.includes(log.today)) week.days.push(log.today)
}

/* ── the deck ─────────────────────────────────────────── */
export type Kind = 'recall' | 'teach' | 'chocolate' | 'checkin' | 'insider' | 'quest' | 'recap'
export interface DeckCard {
  id: string
  kind: Kind
  skill?: string
  title: string
  line: string
  q?: Question
  /** insider cards cite the knowledge base (DLY-04); a card without one is never dealt */
  source?: string
  /** quests carry a true deadline (DLY-05) */
  due?: string
  optional?: boolean
  /** NB-07: a saved mistake asked again. Practice only: retrying a saved question logs no evidence (R-185). */
  retry?: boolean
}
export const KIND_WORD: Record<Kind, string> = { recall: 'Recall', teach: 'Teach it back', chocolate: 'Chocolate problem', checkin: 'Outside check-in', insider: 'Insider', quest: 'Quest', recap: 'Class recap' }

const INSIDER: Record<PersonaId, { title: string; line: string; source: string }[]> = {
  sde: [
    { title: 'Round one is mostly arrays and trees', line: 'In our 10 past placement papers, 9 opened with one of the two.', source: 'Placement papers, 2022 to 2025' },
    { title: 'SQL comes up in backend rounds', line: 'Backend roles at product companies asked a join or a GROUP BY in 6 of 8 reports.', source: 'Placement reports, 2024' }
  ],
  pm: [
    { title: 'Founders talk to users weekly', line: 'The incubator’s first-year teams that kept a weekly interview habit were the ones still running a year on.', source: 'Incubator cohort notes, 2024' },
    { title: 'Pitches start with the problem', line: 'Judges at the last three campus pitch days scored the first minute highest.', source: 'Pitch day rubric, E-cell' }
  ]
}

/** A small seeded shuffle, so the deck is the same for the same student on the same day (DLY, "seeded"). */
const seed = (s: string) => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7)
const quiz = (id: string, day: number) => {
  const qs = TEST_OUT[id]
  return qs ? qs[seed(`${id}${day}`) % qs.length] : undefined
}

/** Exam week (campus weather, PACK-09): no quests, fewer cards, quieter words. */
export const examWeek = (day = log.today) => phaseOn(day) === 'exam'

export function buildDeck(day = log.today, cards: Skill[] = activeSkills(), who: PersonaId = journey.personaId): DeckCard[] {
  const out: DeckCard[] = []
  const quiet = examWeek(day)
  /* DLY-01 recall, 1 to 3: due reviews first (Shaky), then cards in progress. A card with no question becomes a teach-back (DLY-07). */
  const blank = cards.find((s) => !testable(s) && !s.readOnly && s.weight === 'core')
  const due = [...cards.filter((s) => s.proof === 'fading'), ...cards.filter((s) => s.proof === 'practising')].slice(0, quiet || blank ? 2 : 3)
  for (const s of due) {
    /* NB-07: a saved mistake on this card comes back first, then a fresh question from the same card */
    const m = mistakeFor(s.id)
    if (m?.ask) out.push({ id: `mistake-${s.id}`, kind: 'recall', skill: s.id, title: s.t, line: 'The one you saved after missing it. Then a fresh one.', q: { q: m.text, options: m.ask.options, right: m.ask.right, level: 'Medium' }, retry: true })
    const q = testable(s) ? quiz(s.id, day) : undefined
    if (q) out.push({ id: `recall-${s.id}`, kind: 'recall', skill: s.id, title: s.t, line: s.proof === 'fading' ? 'A review is due. One question holds it.' : 'One question, from where you left off.', q })
    else out.push({ id: `teach-${s.id}`, kind: 'teach', skill: s.id, title: s.t, line: 'No question for this yet. Explain it in two lines, as if to a junior.' })
  }
  /* an uncheckable card in the plan gets the teach-back even if it isn't due, so the deck grows the bank (DLY-07) */
  if (blank && !out.some((c) => c.skill === blank.id)) out.push({ id: `teach-${blank.id}`, kind: 'teach', skill: blank.id, title: blank.t, line: 'No question for this yet. Explain it in two lines, as if to a junior.' })
  /* CLS-01 class recap: after a timetabled class, two quick questions on that lecture's topic, so the degree course gets evidence */
  const cls = who === 'sde' ? classOn(day) : null
  const recapQs = cls ? TEST_OUT[cls.card] ?? [] : []
  recapQs.slice(0, 2).forEach((q, i) => out.push({ id: `recap-${day}-${i}`, kind: 'recap', skill: cls!.card, title: `After today’s ${cls!.t} class`, line: i === 0 ? 'Two quick ones on the lecture. This is the first.' : 'And the second one.', q }))
  /* DLY-02 chocolate problem, optional: a harder question on a proven card */
  const proven = cards.filter((s) => s.proof === 'proven' && TEST_OUT[s.id])
  const choc = proven[seed(`c${day}`) % Math.max(1, proven.length)]
  if (choc && !quiet) {
    const hard = TEST_OUT[choc.id]!.find((q) => q.level === 'Hard')
    if (hard) out.push({ id: `choc-${choc.id}`, kind: 'chocolate', skill: choc.id, title: choc.t, line: 'One hard one, on a card you’ve proven. Optional.', q: hard, optional: true })
  }
  /* DLY-04 insider, about 2 days a week, always sourced */
  if (day % 7 === 0 || day % 7 === 3) {
    const pool = INSIDER[who]
    const ins = pool[seed(`i${day}`) % pool.length]!
    out.push({ id: `insider-${day}`, kind: 'insider', title: ins.title, line: ins.line, source: ins.source })
  }
  /* DLY-05 quest, about 1 day a week, with a true deadline only (the mid-sem); never in exam week */
  if (!quiet && who === 'sde' && day % 7 === 0 && day < MIDSEM.day) out.push({ id: `quest-${day}`, kind: 'quest', title: `Three timed ${MIDSEM.t} sets before the mid-sem`, line: 'Twenty minutes each. The exam is a real date, not ours.', due: dayLabel(MIDSEM.day) })
  return out.slice(0, 5)
}

/** The deck as dealt for the day: answering a card changes the cards, but never re-deals the deck under the student. */
const dealt = new Map<string, DeckCard[]>()
export function todaysDeck(day = log.today, who: PersonaId = journey.personaId) {
  const k = `${who}:${day}`
  if (!dealt.has(k)) dealt.set(k, buildDeck(day, activeSkills(), who))
  return dealt.get(k)!
}

/* ── playing a card ───────────────────────────────────── */
export const deckState = proxy({ done: {} as Record<string, 'pass' | 'miss' | 'skip' | 'kept' | 'declined'>, result: {} as Record<string, 'pass' | 'miss'>, sure: { right: 0, total: 0 } })
/** The card leaves the deck when the student moves on, so the answer's feedback stays on screen until then. */
export const finish = (card: DeckCard) => (deckState.done[card.id] = deckState.result[card.id] ?? 'skip')
/**
 * A swipe alone never moves proof (PRN-01). Only `answer()` with a right answer counts: it holds a due review
 * (Shaky to Proven), adds evidence to a card in progress, and is one proof for the week.
 */
export function answer(card: DeckCard, pick: number, sure: boolean) {
  if (!card.q || !card.skill) return false
  const right = pick === card.q.right
  deckState.sure.total += sure ? 1 : 0
  deckState.sure.right += sure && right ? 1 : 0
  deckState.result[card.id] = right ? 'pass' : 'miss'
  if (!right || card.retry) return right
  const s = activeSkills().find((x) => x.id === card.skill)
  if (s?.proof === 'fading') setProof(s.id, 'proven', `Review held on ${dayLabel(log.today)}`)
  else record({ card: card.skill, what: card.kind === 'chocolate' ? 'Chocolate problem, alone' : 'Daily deck recall', strength: card.kind === 'chocolate' ? 'strong' : 'medium', item: card.q.q, right: true, unseenAlone: card.kind === 'chocolate' }, log.today)
  pass()
  return true
}
/** DLY-07: a teach-back graded on a say-back checklist by code. A pass moves a card to In progress, never Proven. */
export const SAY_BACK: Record<string, string[]> = { project: ['deploy', 'user', 'url', 'server', 'live', 'host'] }
export function teachBack(card: DeckCard, text: string) {
  const words = SAY_BACK[card.skill ?? ''] ?? []
  const hits = words.filter((w) => text.toLowerCase().includes(w)).length
  const ok = text.trim().split(/\s+/).length >= 8 && (words.length === 0 || hits >= 2)
  deckState.result[card.id] = ok ? 'pass' : 'miss'
  if (ok && card.skill) {
    const s = activeSkills().find((x) => x.id === card.skill)
    if (s && (s.proof === 'new' || s.proof === 'claimed')) setProof(s.id, 'practising', 'Taught it back in two lines')
    pass()
  }
  return ok
}
export const skip = (card: DeckCard) => (deckState.done[card.id] = card.kind === 'quest' ? 'declined' : 'skip')
export const keepCard = (card: DeckCard) => (deckState.done[card.id] = 'kept')
export const left = (deck: DeckCard[]) => deck.filter((c) => !deckState.done[c.id])

/* ── to-dos (TODO-01 to TODO-04) ──────────────────────── */
export type TodoKind = 'Learn' | 'Practise' | 'Build' | 'Meet' | 'Join' | 'Apply' | 'Prepare' | 'Register' | 'Reflect'
export interface Todo {
  id: string
  persona: PersonaId
  kind: TodoKind
  t: string
  /** the plan's own path: goal → card → this step (TODO-04) */
  path: string[]
  source: string
  where: string
  when: string
  /** how it comes back as evidence (TODO-03) */
  check: string
  skill?: string
  state: 'open' | 'accepted' | 'skipped' | 'checked'
  reason?: string
}
export const SKIP_WHY = ['Not this week', 'Not my goal', 'Already done', 'Something else']
const TODOS = (): Todo[] => [
  { id: 'td-lec', persona: 'sde', kind: 'Learn', t: 'Read section 6.2 of Open Data Structures, on search trees', path: ['Backend engineer', 'Data structures', 'Search trees'], source: 'Open Data Structures, free', where: 'Anywhere, 20 min', when: 'Before Thursday', check: 'A 2-minute check on Search trees', skill: 'bst', state: 'open' },
  { id: 'td-prac', persona: 'sde', kind: 'Practise', t: 'Do 3 medium graph problems on a practice site', path: ['Backend engineer', 'Data structures', 'Graphs'], source: 'Practice sites list', where: 'Your laptop, 45 min', when: 'This weekend', check: 'A 2-minute check on Graphs', skill: 'graphs', state: 'open' },
  { id: 'td-club', persona: 'sde', kind: 'Join', t: 'The coding club’s mock round is on Friday', path: ['Backend engineer', 'Interviews', 'Mock rounds'], source: 'Coding club notice board', where: 'LHC 104, 6 pm', when: 'Friday', check: 'Two lines on what they asked', state: 'open' },
  { id: 'td-users', persona: 'pm', kind: 'Practise', t: 'Sit in on one user interview at the incubator', path: ['Product founder', 'Customers', 'Customer interviews'], source: 'Incubator calendar', where: 'Incubator, any slot', when: 'This week', check: 'A 2-minute check on Customer interviews', skill: 'interviews', state: 'open' },
  { id: 'td-ecell', persona: 'pm', kind: 'Join', t: 'E-cell pitch practice is on Saturday', path: ['Product founder', 'Business', 'Pitching'], source: 'E-cell notice', where: 'Seminar hall, 4 pm', when: 'Saturday', check: 'Two lines on the feedback you got', state: 'open' }
]
export const todos = proxy({ list: TODOS() })
/** TODO-01: at most three open, for the student's leading journey. */
export const openTodos = () => todos.list.filter((t) => t.persona === journey.personaId && (t.state === 'open' || t.state === 'accepted')).slice(0, 3)
export function acceptTodo(id: string) {
  const t = todos.list.find((x) => x.id === id)
  if (t) t.state = 'accepted'
}
export function skipTodo(id: string, reason: string) {
  const t = todos.list.find((x) => x.id === id)
  if (!t) return
  t.state = 'skipped'
  t.reason = reason
  log.corrections.push({ id: `p-${id}`, persona: t.persona, day: log.today, what: `Preference: ${reason.toLowerCase()}`, detail: `You said this about “${t.t}”` })
}
export function checkTodo(id: string) {
  const t = todos.list.find((x) => x.id === id)
  if (t) t.state = 'checked'
}

/* ── the comeback (CMB-01 to CMB-03) ──────────────────── */
export const GOT_IN_WAY = ['Exams', 'Fest', 'Too hard', 'Lost interest', 'Forgot', 'Other']
/** The warm-up: a proven card the student is most likely to get right, so the first 30 seconds is a win. */
export function warmUp(cards: Skill[] = activeSkills()): DeckCard | null {
  const s = cards.find((x) => x.proof === 'proven' && TEST_OUT[x.id]) ?? cards.find((x) => TEST_OUT[x.id])
  if (!s) return null
  const q = TEST_OUT[s.id]!.find((x) => x.level === 'Easy') ?? TEST_OUT[s.id]![0]!
  return { id: `warm-${s.id}`, kind: 'recall', skill: s.id, title: s.t, line: 'One you know. To warm up.', q }
}
/** What the answer changes at once (CMB-03): too hard shortens steps, exams turns on campus weather. */
export function gotInWay(why: string) {
  log.memories.push({ id: `m-cmb-${log.memories.length}`, persona: journey.personaId, day: log.today, what: `What got in the way: ${why.toLowerCase()}`, detail: 'Asked once, after a comeback' })
  return why === 'Too hard' ? 'Shorter steps for the next week.' : why === 'Exams' ? 'Exam weeks now go quiet on their own.' : 'Noted. The plan fits what’s there.'
}
export const comeback = proxy({ on: false, stage: 'warm' as 'warm' | 'why' | 'done' })

/** Today's "Also waiting" counts (NAV-07): the deck, changes and to-dos, each opening from there. */
export const goalLine = () => `${goalName()}: ${persona().aim}`

export function resetToday() {
  week.days = [-3, -1]
  week.proofs = 5
  week.target = WEEK_TARGET
  deckState.done = {}
  deckState.result = {}
  dealt.clear()
  deckState.sure = { right: 0, total: 0 }
  todos.list = TODOS()
  comeback.on = false
  comeback.stage = 'warm'
}

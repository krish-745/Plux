/**
 * Today on /mvp, in code (NAV-07, R-227, DLY-01 to DLY-09, R-032, ECO-04, ECO-06, R-156, R-196, CMB-01 to CMB-04, R-195,
 * TODO-01 to TODO-04, R-038). Pure functions over sample data; no model decides any of them. Tests: rules.test.ts.
 */
import type { PersonaId, Proof } from '@/base/journey'

/* ── The Daily Deck (DLY): 3 to 5 cards, about 5 minutes, built by code and seeded by student and date ── */
export type Kind = 'recall' | 'teach' | 'insider' | 'outside' | 'quest' | 'puzzle'
export interface DeckQ { ask: string; options: string[]; right: string }
export interface DeckCard {
  id: string
  kind: Kind
  /** the plan card it belongs to */
  card: string
  cardT: string
  title: string
  body?: string
  q?: DeckQ
  /** insider cards cite the knowledge base, never invented (DLY-04) */
  source?: string
  /** quests carry a true deadline (DLY-05) */
  due?: string
}
export const KIND_WORD: Record<Kind, string> = { recall: 'Recall', teach: 'Teach it back', insider: 'Insider', outside: 'Outside check-in', quest: 'Quest', puzzle: 'Daily puzzle' }
/** What a right swipe does, per kind: two words on the button. */
export const YES_WORD: Record<Kind, string> = { recall: 'Answer it', teach: 'Write it', insider: 'Got it', outside: 'Did it', quest: 'On it', puzzle: 'Try it' }

interface Due { card: string; t: string; proof: Proof; q?: DeckQ }
/** The pool for each student: cards due a review or in progress, with one question each where the bank has one. */
const DUE: Record<PersonaId, Due[]> = {
  sde: [
    { card: 'recursion', t: 'Recursion', proof: 'fading', q: { ask: 'Every recursive function needs one of these to stop. Which?', options: ['A base case', 'A loop', 'A global'], right: 'A base case' } },
    { card: 'bst', t: 'Search trees', proof: 'practising', q: { ask: 'In a search tree, where is the smallest key?', options: ['Leftmost node', 'The root', 'Rightmost node'], right: 'Leftmost node' } },
    { card: 'sched', t: 'Scheduling', proof: 'practising', q: { ask: 'Which scheduler can starve a long job?', options: ['Shortest job first', 'Round robin', 'First come, first served'], right: 'Shortest job first' } },
    { card: 'project', t: 'A deployed project', proof: 'new' }
  ],
  pm: [
    { card: 'metrics', t: 'Metrics', proof: 'fading', q: { ask: 'Which number tells you people came back?', options: ['Retention', 'Signups', 'Downloads'], right: 'Retention' } },
    { card: 'interviews', t: 'Customer interviews', proof: 'practising', q: { ask: 'Which is a leading question?', options: ['Would you use this?', 'What did you do last time?', 'Walk me through it'], right: 'Would you use this?' } },
    { card: 'priority', t: 'Prioritising', proof: 'practising', q: { ask: 'Same impact, half the effort. Which goes first?', options: ['The cheaper one', 'The newer one', 'Either'], right: 'The cheaper one' } },
    { card: 'proto', t: 'Prototyping', proof: 'new' }
  ]
}
const INSIDER: Record<PersonaId, Omit<DeckCard, 'id' | 'kind'>> = {
  sde: { card: 'graphs', cardT: 'Graphs', title: 'Round one at most product companies has one graph question.', body: 'Breadth-first search covers most of them.', source: 'Placement debriefs, 2025, in the knowledge base' },
  pm: { card: 'interviews', cardT: 'Customer interviews', title: 'Founders who log five interviews a week pivot sooner.', body: 'Writing them down is what makes the pattern visible.', source: 'Incubator cohort notes, 2025, in the knowledge base' }
}
const OUTSIDE: Record<PersonaId, Omit<DeckCard, 'id' | 'kind'>> = {
  sde: { card: 'bst', cardT: 'Search trees', title: 'Did you watch MIT 6.006, lecture 5?', body: 'One question on it after.', q: { ask: 'After inserting 1, 2, 3 in order, the tree is…', options: ['A straight line', 'Balanced', 'Empty'], right: 'A straight line' } },
  pm: { card: 'interviews', cardT: 'Customer interviews', title: 'Did you talk to a third student this week?', body: 'One question on it after.', q: { ask: 'What did they do last time they hit the problem?', options: ['I asked that', 'I forgot to ask', 'They hadn’t hit it'], right: 'I asked that' } }
}
const QUEST: Record<PersonaId, Omit<DeckCard, 'id' | 'kind'> | null> = {
  sde: { card: 'sched', cardT: 'Scheduling', title: 'The OS mid-sem is on Tue 1 Dec.', body: 'Three past papers, one a day, from Saturday.', due: 'Tue 1 Dec' },
  pm: null
}

/** A small deterministic hash, so the same student on the same day gets the same deck (R-032). */
export function seed(s: string) {
  let h = 2166136261
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619)
  return h >>> 0
}

export interface DeckOpts { persona: PersonaId; day: number; examWeek?: boolean; hasOutside?: boolean }
/**
 * 1 to 3 recall cards (a card with no question becomes a two-line teach-back, DLY-07), then an insider about two days
 * a week, an outside check-in when there's an open outside step, and a quest about one day a week, only with a true
 * deadline. Exam week is quiet: recall only. No kind twice in a row of days is the engine's job (DLY-09); here a
 * kind appears at most once a deck. The daily puzzle (DLY-02) waits on Q-CHOC and is never dealt yet.
 */
export function deckFor({ persona, day, examWeek = false, hasOutside = true }: DeckOpts): DeckCard[] {
  const h = seed(`${persona}:${day}`)
  const due = DUE[persona]
  const n = 1 + (h % 3) // 1 to 3 recall cards
  const start = (h >>> 3) % due.length
  const picked = Array.from({ length: n }, (_, i) => due[(start + i) % due.length]!)
  // fading first, so the review about to lapse leads; a card with a question before a teach-back
  picked.sort((a, b) => (a.proof === 'fading' ? 0 : 1) - (b.proof === 'fading' ? 0 : 1) || (a.q ? 0 : 1) - (b.q ? 0 : 1))
  const recall: DeckCard[] = picked.map((d, i) =>
    d.q
      ? { id: `r${i}-${d.card}`, kind: 'recall', card: d.card, cardT: d.t, title: d.t, q: d.q }
      : { id: `t${i}-${d.card}`, kind: 'teach', card: d.card, cardT: d.t, title: 'No test for this yet. Teach it back in two lines?' }
  )
  if (examWeek) return recall.slice(0, 3)
  const out = [...recall]
  const dow = ((day % 7) + 7 + 4) % 7 // day 0 is a Thursday (4)
  if (dow === 1 || dow === 4) out.push({ id: `i-${day}`, kind: 'insider', ...INSIDER[persona] })
  if (hasOutside) out.push({ id: `o-${day}`, kind: 'outside', ...OUTSIDE[persona] })
  const quest = QUEST[persona]
  if (quest && dow === 4) out.push({ id: `q-${day}`, kind: 'quest', ...quest })
  while (out.length < 3) out.push({ id: `i2-${day}`, kind: 'insider', ...INSIDER[persona] })
  return out.slice(0, 5)
}

/** The first screen is a question (LOOP-28): the deck's first card that has one. */
export const firstQuestion = (deck: DeckCard[]) => deck.find((c) => c.kind === 'recall' && c.q)

/**
 * A swipe right is not a pass (R-032): only a right answer holds the review and counts for the week. A wrong answer
 * leaves the proof as it was; a review due stays due.
 */
export function afterAnswer(proof: Proof, right: boolean): { proof: Proof; counts: boolean } {
  if (!right) return { proof, counts: false }
  return { proof: proof === 'fading' ? 'proven' : proof, counts: true }
}

/* ── The week (ECO-04, R-196): kept with 4 proof-days by default; the student sets 2 to 7 ── */
export const WEEK_TARGET = 4
export function week(days: boolean[], target = WEEK_TARGET) {
  const t = Math.max(2, Math.min(7, target))
  const kept = days.filter(Boolean).length
  return { kept, target: t, left: Math.max(0, t - kept), done: kept >= t }
}

/* ── The stop line (ECO-06, R-156): when the day's work is done, Today says so and offers only a small Keep going ── */
export const stopLine = (proofs: number, points: number) => `${proofs} ${proofs === 1 ? 'proof' : 'proofs'}, +${points}. That’s the day.`
export const dayDone = (deckLeft: number, stepDone: boolean) => deckLeft === 0 && stepDone

/* ── Comebacks (CMB-01 to CMB-04, R-195): the line is the student's own long gap plus 2, held between 3 and 10 days ── */
export const lapseLine = (longGap: number) => Math.max(3, Math.min(10, longGap + 2))
/** The gap a rhythm usually leaves: daily 1, every other day 2, twice a week 4, weekends only 6, once a week 7. */
export const RHYTHM_GAP = { daily: 1, alternate: 2, twice: 4, weekends: 6, weekly: 7 } as const
export const isComeback = (away: number, longGap: number) => away >= lapseLine(longGap)
/** Rapid fire again only past twice the line (CMB-04). R-048 says 14 days; that conflict is open for the lead. */
export const needsRapidFire = (away: number, longGap: number) => away >= 2 * lapseLine(longGap)
/** "What got in the way?" is asked at most once a month. */
export const askWhy = (lastAsked: number | null, today: number) => lastAsked === null || today - lastAsked >= 30
export const WHY_CHIPS = ['Exams', 'Fell ill', 'Travel', 'Lost the thread', 'Rather not say']

/* ── Proactive to-dos (TODO-01 to TODO-04, R-038): at most 3 open, proposed never forced ── */
export interface Todo {
  id: string
  kind: 'Watch' | 'Read' | 'Build' | 'Talk to someone' | 'Practise'
  title: string
  /** names a plan card (R-038) */
  card: string
  cardT: string
  why: string
  place: string
  mins: number
  /** how it's checked when they're back (TODO-03): a 2-minute check or a short viva */
  check: string
  /** goal → card → skill → this step (TODO-04) */
  path: [string, string, string, string]
}
export const SKIP_WHY = ['No time this week', 'Already done it', 'Not useful for me', 'Something else']
const TODOS: Record<PersonaId, Todo[]> = {
  sde: [
    { id: 'td-ocw5', kind: 'Watch', title: 'MIT 6.006, lecture 5', card: 'bst', cardT: 'Search trees', why: 'You missed two placements yesterday. The lecture walks the same insert.', place: 'MIT OpenCourseWare', mins: 50, check: 'A 2-minute check when you’re back', path: ['Backend engineer', 'Search trees', 'Inserting a key', 'Watch lecture 5'] },
    { id: 'td-pp', kind: 'Practise', title: 'One OS past paper, timed', card: 'sched', cardT: 'Scheduling', why: 'Scheduling is a third of the mid-sem on Tue 1 Dec.', place: 'Past papers, CS310', mins: 45, check: 'Marked on the paper’s own scheme', path: ['Backend engineer', 'Scheduling', 'Round robin', 'Sit the 2024 paper'] },
    { id: 'td-api', kind: 'Build', title: 'Put one endpoint online', card: 'project', cardT: 'A deployed project', why: 'A deployed project is a core card with nothing shipped yet.', place: 'Your laptop, any free host', mins: 90, check: 'A 3-question viva on what you built', path: ['Backend engineer', 'A deployed project', 'Shipping', 'One live endpoint'] }
  ],
  pm: [
    { id: 'td-talk', kind: 'Talk to someone', title: 'Interview a third student', card: 'interviews', cardT: 'Customer interviews', why: 'Two logged so far; one led the witness.', place: 'Hostel mess, after dinner', mins: 20, check: 'A 3-question viva on what they said', path: ['Product founder', 'Customer interviews', 'Asking about last time', 'Talk to a third student'] },
    { id: 'td-read', kind: 'Read', title: 'The retention chapter', card: 'metrics', cardT: 'Metrics', why: 'Metrics is fading, and retention is the part that slipped.', place: 'Library, Lean Analytics', mins: 30, check: 'A 2-minute check when you’re back', path: ['Product founder', 'Metrics', 'Retention', 'Read one chapter'] }
  ]
}
export const MAX_TODOS = 3
export const todosFor = (p: PersonaId) => TODOS[p].slice(0, MAX_TODOS)

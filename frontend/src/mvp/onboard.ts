/**
 * Day 0 on /mvp, the rules (LOOP-20, LOOP-21, LOOP-23, `03c` §3.1). Proof before the goal: "What could you teach a
 * junior?", three questions on it that can prove the card, then the goal, then rapid fire to find one gap.
 * All of it is code. No model picks a question, grades an answer or decides when to stop.
 */
import type { PersonaId, Proof } from '@/base/journey'
import type { JourneyId } from './prefs'

export interface Q { skill: string; ask: string; code?: string; options: string[]; right: string }
export const DONT = 'Don’t know'

/** What a student could teach a junior: one first-year skill per tile, before any goal is chosen. */
export const TEACH: { id: string; t: string; art: string; s: string }[] = [
  { id: 'arrays', t: 'Arrays', art: 'stack', s: 'Indexing, loops over a list' },
  { id: 'recursion', t: 'Recursion', art: 'loop', s: 'A function that calls itself' },
  { id: 'bst', t: 'Search trees', art: 'tree', s: 'Smaller left, bigger right' },
  { id: 'problem', t: 'Framing a problem', art: 'query', s: 'The problem before the app' },
  { id: 'metrics', t: 'Metrics', art: 'chart', s: 'Which number tells the truth' }
]

/** The test-out: three questions on the named topic, easiest first. Three of three, sure, proves the card. */
export const TESTOUT: Record<string, [Q, Q, Q]> = {
  arrays: [
    { skill: 'arrays', ask: 'What is a[2] if a = [4, 9, 1, 7]?', options: ['4', '9', '1', DONT], right: '1' },
    { skill: 'arrays', ask: 'What does this print?', code: 'a = [3, 1, 2]\ns = 0\nfor x in a:\n    s = s + x\nprint(s)', options: ['3', '5', '6', DONT], right: '6' },
    { skill: 'arrays', ask: 'Finding a value in an unsorted array of n items takes, at worst…', options: ['1 step', 'log n steps', 'n steps', DONT], right: 'n steps' }
  ],
  recursion: [
    { skill: 'recursion', ask: 'Every recursive function needs a…', options: ['Loop', 'Base case', 'Global variable', DONT], right: 'Base case' },
    { skill: 'recursion', ask: 'What does this print?', code: 'def f(n):\n    if n == 0: return 0\n    return n + f(n - 1)\n\nprint(f(3))', options: ['3', '5', '6', DONT], right: '6' },
    { skill: 'recursion', ask: 'What happens with f(-1), using the same f?', options: ['Returns -1', 'Returns 0', 'Never stops', DONT], right: 'Never stops' }
  ],
  bst: [
    { skill: 'bst', ask: 'In a search tree, where do smaller keys go?', options: ['Left', 'Right', 'Either side', DONT], right: 'Left' },
    { skill: 'bst', ask: 'A search tree has 8 at the top, 3 to its left, and 6 right of 3. Where does 7 go?', options: ['Left of 6', 'Right of 6', 'Left of 8', DONT], right: 'Right of 6' },
    { skill: 'bst', ask: 'Which walk prints a search tree’s keys in sorted order?', options: ['Pre-order', 'In-order', 'Level order', DONT], right: 'In-order' }
  ],
  problem: [
    { skill: 'problem', ask: 'Which of these is a problem, not a solution?', options: ['We need an app', 'Students miss deadlines', 'Add a calendar', DONT], right: 'Students miss deadlines' },
    { skill: 'problem', ask: 'Which question gets you the most honest answer?', options: ['Would you pay for this?', 'How did you solve this last time?', 'Do you like the idea?', DONT], right: 'How did you solve this last time?' },
    { skill: 'problem', ask: 'Three friends said they’d use it. What do you know?', options: ['People want it', 'Three people were polite', 'It will grow', DONT], right: 'Three people were polite' }
  ],
  metrics: [
    { skill: 'metrics', ask: 'Which number says people keep using it?', options: ['Signups', 'Weekly users who come back', 'App downloads', DONT], right: 'Weekly users who come back' },
    { skill: 'metrics', ask: 'Signups are up 40%, but weekly users are flat. What do you check first?', options: ['Ad spend', 'Whether new signups come back', 'App store rating', DONT], right: 'Whether new signups come back' },
    { skill: 'metrics', ask: '100 signed up in week 1. 20 came back in week 4. Week-4 retention is…', options: ['80%', '20%', '4%', DONT], right: '20%' }
  ]
}

export interface Answer { q: Q; pick: string; sure: boolean }
export const isRight = (a: Answer) => a.pick === a.q.right
/** What the test-out proves (MOD-01): three right and sure is Proven, two right is In progress, less starts there. */
export function testoutProof(answers: Answer[]): Proof {
  const right = answers.filter(isRight).length
  const clean = answers.filter((a) => isRight(a) && a.sure).length
  if (answers.length >= 3 && clean === 3) return 'proven'
  if (right >= 2) return 'practising'
  return 'new'
}
/** The evidence line the test-out writes onto the card, in MOD-08's words. */
export function testoutLine(answers: Answer[]) {
  const right = answers.filter(isRight).length
  const guessed = answers.filter((a) => isRight(a) && !a.sure).length
  return `${right} of ${answers.length} on the test-out${guessed ? `, ${guessed} a guess` : ''}`
}

/** "First evidence in 1 min 40 s" (LOOP-21's first clock), from two timestamps. */
export function clock(ms: number) {
  const s = Math.max(1, Math.round(ms / 1000))
  const m = Math.floor(s / 60)
  return m ? `${m} min ${s % 60} s` : `${s} s`
}

/* ── the student who claims nothing: a micro-lesson on one first-year skill, then a check that ends at Beginner ── */
export const MICRO = {
  skill: 'arrays',
  beats: [
    { say: 'An array is a row of boxes. Each box has a number, starting at 0.', show: ['4', '9', '1', '7'] },
    { say: 'a[0] is the first box. a[2] is the third.', show: ['a[0]', 'a[1]', 'a[2]', 'a[3]'] }
  ],
  check: { skill: 'arrays', ask: 'So if a = [5, 8, 2], what is a[1]?', options: ['5', '8', '2', DONT], right: '8' } as Q
}

/* ── rapid fire (LOOP-20): the goal's top skills, one question each, 3 to 8, stops early on the first gap ── */
const RAPID: Record<PersonaId, Q[]> = {
  sde: [
    { skill: 'graphs', ask: 'Shortest path in an unweighted graph: which search?', options: ['Depth-first', 'Breadth-first', 'Binary search', DONT], right: 'Breadth-first' },
    { skill: 'sched', ask: 'Round robin gives each process…', options: ['A fixed time slice', 'The CPU until it ends', 'The shortest job first', DONT], right: 'A fixed time slice' },
    { skill: 'sql', ask: 'Which keeps only groups with more than 5 rows?', options: ['WHERE', 'HAVING', 'ORDER BY', DONT], right: 'HAVING' },
    { skill: 'recursion', ask: 'Fibonacci by plain recursion is slow because…', options: ['It repeats work', 'Recursion is slow', 'Numbers get big', DONT], right: 'It repeats work' },
    { skill: 'bst', ask: 'A search tree built from 1, 2, 3, 4 in order looks like…', options: ['A balanced tree', 'A straight line', 'A full tree', DONT], right: 'A straight line' },
    { skill: 'arrays', ask: 'Two sorted arrays of n each merge in…', options: ['n steps', '2n steps', 'n² steps', DONT], right: '2n steps' },
    { skill: 'net', ask: 'Which one keeps packets in order?', options: ['UDP', 'TCP', 'IP', DONT], right: 'TCP' },
    { skill: 'timed', ask: 'A 45-minute round, 3 problems. First one takes 25 minutes. You…', options: ['Finish it anyway', 'Note it and move on', 'Start over', DONT], right: 'Note it and move on' }
  ],
  pm: [
    { skill: 'interviews', ask: 'Best first question in a customer interview?', options: ['Would you use this?', 'Tell me about the last time…', 'What features do you want?', DONT], right: 'Tell me about the last time…' },
    { skill: 'segments', ask: 'Your first users should be…', options: ['Everyone', 'The group with the worst pain', 'Your friends', DONT], right: 'The group with the worst pain' },
    { skill: 'metrics', ask: 'Which one is a vanity metric?', options: ['Total signups', 'Week-4 retention', 'Paid conversions', DONT], right: 'Total signups' },
    { skill: 'priority', ask: 'Two features, same effort. Pick the one that…', options: ['Looks better', 'Moves your one metric', 'A friend asked for', DONT], right: 'Moves your one metric' },
    { skill: 'proto', ask: 'A prototype’s job is to…', options: ['Impress investors', 'Test one guess cheaply', 'Be the first version', DONT], right: 'Test one guess cheaply' },
    { skill: 'unit', ask: 'You make ₹200 a user and spend ₹300 to get one. You…', options: ['Grow faster', 'Lose money on each user', 'Break even', DONT], right: 'Lose money on each user' },
    { skill: 'pitch', ask: 'A pitch opens with…', options: ['The team', 'The problem', 'The funding ask', DONT], right: 'The problem' },
    { skill: 'problem', ask: '“Students need a better app” is…', options: ['A problem', 'A solution in disguise', 'A segment', DONT], right: 'A solution in disguise' }
  ]
}
export const RAPID_MIN = 3
export const RAPID_MAX = 8
/** The rapid-fire queue for a goal, skipping the topic already tested out. */
export const rapidFor = (goal: PersonaId, skip?: string) => RAPID[goal].filter((q) => q.skill !== skip).slice(0, RAPID_MAX)
/**
 * Stop when one more answer wouldn't change week one: a gap found after at least three questions (week one starts on
 * it), or the queue is done. A "Don't know" is a gap too.
 */
export function rapidDone(answers: Answer[], queue: Q[]) {
  if (answers.length >= Math.min(RAPID_MAX, queue.length)) return true
  return answers.length >= RAPID_MIN && answers.some((a) => !isRight(a))
}
/** The one gap rapid fire names: the first miss. Null when there was none. */
export const gapOf = (answers: Answer[]) => answers.find((a) => !isRight(a))?.q.skill ?? null

/* ── coming back part-way (ONB resume): the step and the answers survive a reload ── */
const KEY = 'funda-onb-v1'
/** `spent` is time on task so far, so the first-evidence clock never counts the time a student was away. */
export interface Saved { at: number; name?: string; goal?: PersonaId | ''; topic?: string; spent?: number; tests?: Answer[]; rapid?: Answer[]; firstAt?: number }
export function loadOnb(): Saved | null {
  try {
    const raw = window.localStorage.getItem(KEY)
    return raw ? (JSON.parse(raw) as Saved) : null
  } catch {
    return null
  }
}
export function saveOnb(s: Saved) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(s))
  } catch {
    /* storage blocked: the flow still works, it just won't resume */
  }
}
export function clearOnb() {
  try {
    window.localStorage.removeItem(KEY)
  } catch {
    /* nothing saved */
  }
}

/* ── YAP-01: the front door for the undecided ──
 * "Not sure yet" opens a short talk: what you enjoy, what you've tried, what you're afraid of. Code turns the answers
 * into two or three trial journeys, never a commitment. The fear doesn't steer the trials; Plux answers it. */

export interface UnsureQ { id: 'enjoy' | 'tried' | 'afraid'; ask: string; options: { t: string; leans: JourneyId[] }[] }
export const UNSURE: UnsureQ[] = [
  { id: 'enjoy', ask: 'What do you lose track of time doing?', options: [
    { t: 'Building something that works', leans: ['sde', 'ai'] },
    { t: 'Making things look right', leans: ['design'] },
    { t: 'Working out what people need', leans: ['pm', 'design'] },
    { t: 'Poking at data', leans: ['ai'] }
  ] },
  { id: 'tried', ask: 'What have you tried, even once?', options: [
    { t: 'A coding contest', leans: ['sde'] },
    { t: 'Running a club event', leans: ['pm'] },
    { t: 'A poster or a fest design', leans: ['design'] },
    { t: 'An ML course', leans: ['ai'] },
    { t: 'Nothing yet', leans: [] }
  ] },
  { id: 'afraid', ask: 'And what worries you most about picking?', options: [
    { t: 'Wasting a year on the wrong thing', leans: [] },
    { t: 'AI taking the job', leans: [] },
    { t: 'Not being good enough', leans: [] },
    { t: 'Falling behind friends', leans: [] }
  ] }
]
/** What Plux says back to the fear, in one line. It never promises an outcome. */
export const FEAR_LINE: Record<string, string> = {
  'Wasting a year on the wrong thing': 'That’s why these are trials. Two weeks each, and your checks say which one fits.',
  'AI taking the job': 'Every card says whether AI makes it easier or leans on a human edge, so you’ll see it per skill, not as a rumour.',
  'Not being good enough': 'Good enough is a bar you can see here. Each card says what proves it.',
  'Falling behind friends': 'Your plan only compares you with your own last week.'
}
const ORDER: JourneyId[] = ['sde', 'pm', 'ai', 'design']
/** Two or three trial journeys from the answers: every journey an answer leans to, most-leaned first, ties in the
 *  catalogue's order. Fewer than two leans are topped up from the journeys with plans, so the student always has two. */
export function trialsFrom(picks: string[]): JourneyId[] {
  const score = new Map<JourneyId, number>()
  for (const q of UNSURE) for (const o of q.options) if (picks.includes(o.t)) for (const j of o.leans) score.set(j, (score.get(j) ?? 0) + 1)
  const ranked = ORDER.filter((j) => score.has(j)).sort((a, b) => score.get(b)! - score.get(a)! || ORDER.indexOf(a) - ORDER.indexOf(b))
  for (const j of ['sde', 'pm'] as JourneyId[]) if (ranked.length < 2 && !ranked.includes(j)) ranked.push(j)
  return ranked.slice(0, 3)
}
/** Why each trial is there, from the answers that led to it. */
export function trialWhy(j: JourneyId, picks: string[]) {
  const from = UNSURE.flatMap((q) => q.options).filter((o) => picks.includes(o.t) && o.leans.includes(j)).map((o) => o.t.charAt(0).toLowerCase() + o.t.slice(1))
  return from.length ? `You said: ${from.join('; ')}.` : 'A second door, so you’re comparing two.'
}

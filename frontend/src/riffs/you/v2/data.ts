/**
 * You riff v1: sample data for the same student as Today v2 and Plan v1 (Riya, B.Tech CSE, Sem 5, Fri 4 Dec,
 * evening). Shapes follow the backend contracts the realignment found (/tmp/you-align/reports/S-YOU.md):
 * - beliefs: views.py topics[] (state, source, strength, claim) with recent evidence (score, day, attempts);
 * - memory: memory_store {paused, active, proposed, older} with source labels and optional `replaces`;
 * - record: academic_record GET {records, credits_done_by_term}, PATCH {row, replan:{status, version}};
 * - rewards: rewards.py wallet, chalk tier, stamps, shop items with blocked_reason;
 * - habits: habits.py {opted_in, weeks, line}; models: /api/models {models, default, picker}.
 * The skills, terms and record numbers come from Plan v1 so every tab says the same thing. Every number is a fixture.
 */
import { RECORD, RULE, STOPS, TERMS, type ProofState } from '@/riffs/plan/v1/data'

export { RECORD, RULE, STOPS, TERMS, type ProofState }
export { PROOF_WORD, FACE } from '@/riffs/plan/v1/data'

export const STUDENT = { name: 'Riya', line: 'B.Tech CSE · year 3', goal: 'Backend at a product company, by Aug 2027', term: '2026–27 · odd sem' }
/** "today" in the fixtures: Fri 4 Dec 2026 */
export const TODAY = 'Fri 4 Dec'

/* ── beliefs (YOU-10, YOU-11): three separate things per skill ── */
/** how sure Plux is: from how much evidence it has, never from the grade */
export type Sure = 'sure' | 'fairly' | 'unsure' | 'none'
export const SURE_WORD: Record<Sure, string> = { sure: 'Plux is sure', fairly: 'Plux is fairly sure', unsure: 'Plux isn’t sure yet', none: 'No evidence yet' }
/** a dated source behind the why; `span` is the exact words of the why it supports (the underline) */
export interface Source { id: string; day: string; what: string; kind: 'check' | 'board' | 'chat' | 'quiz'; span: string }
export interface Q { q: string; a: string[]; ok: number }
export interface Belief {
  id: string
  /** the evidence line under the proof word (MOD-08), written by code */
  line: string
  why: string
  sure: Sure
  /** how many pieces of evidence */
  n: number
  sources: Source[]
  /** the student's own say, when they gave one */
  say?: string
  /** a 60-second check; none means the bank has no gradable item for it yet */
  check?: Q[]
  /** what a passed check changes (the line and the state), so only those words re-ink */
  pass?: { state: ProofState; line: string; sure: Sure }
  /** what a missed check changes */
  miss?: { state: ProofState; line: string; sure: Sure }
}

const RECURSION_QS: Q[] = [
  { q: 'What stops a recursive function from calling itself forever?', a: ['A base case', 'A global counter', 'The compiler'], ok: 0 },
  { q: 'fib(n) calls fib(n−1) and fib(n−2). Without memo, its time is roughly…', a: ['O(n)', 'O(2ⁿ)', 'O(log n)'], ok: 1 },
  { q: 'Which can always be rewritten as a loop with your own stack?', a: ['Any recursion', 'Only tail recursion', 'None'], ok: 0 },
]
const BST_QS: Q[] = [
  { q: 'An in-order walk of a search tree gives the keys…', a: ['Sorted', 'In insert order', 'Reversed'], ok: 0 },
  { q: 'Deleting a node with two children, it takes the place of…', a: ['Its parent', 'Its in-order successor', 'The root'], ok: 1 },
]
const SCHED_QS: Q[] = [
  { q: 'Round robin, quantum 4: jobs of 5, 3 and 8 ms. Which finishes first?', a: ['The 5 ms job', 'The 3 ms job', 'The 8 ms job'], ok: 1 },
  { q: 'A quantum that’s too small mostly costs…', a: ['Context switches', 'Starvation', 'Memory'], ok: 0 },
]
const GRAPH_QS: Q[] = [
  { q: 'Shortest path by number of edges, unweighted. You reach for…', a: ['DFS', 'BFS', 'Dijkstra'], ok: 1 },
  { q: 'DFS on a graph needs what to avoid looping?', a: ['A visited set', 'A heap', 'Sorted edges'], ok: 0 },
]
const ARRAY_QS: Q[] = [
  { q: 'Two pointers from both ends find a pair summing to k in a sorted array in…', a: ['O(n)', 'O(n log n)', 'O(n²)'], ok: 0 },
  { q: 'Inserting at the front of an array of n items costs…', a: ['O(1)', 'O(n)', 'O(log n)'], ok: 1 },
]

export const BELIEFS: Belief[] = [
  {
    id: 'recursion', line: 'Proven in August, 2 of 4 since', why: 'You missed the base case twice this week, and the last strong pass was 12 days ago.', sure: 'fairly', n: 6,
    sources: [
      { id: 's1', day: 'Wed 2 Dec', what: '2-minute check, 1 of 3', kind: 'check', span: 'missed the base case twice this week' },
      { id: 's2', day: 'Mon 30 Nov', what: 'Board, fib by hand, base case missing', kind: 'board', span: 'missed the base case twice this week' },
      { id: 's3', day: 'Sun 22 Nov', what: '2-minute check, 3 of 3, no hints', kind: 'check', span: 'the last strong pass was 12 days ago' },
    ],
    check: RECURSION_QS,
    pass: { state: 'proven', line: 'Proven in August, 3 of 5 since, today', sure: 'sure' },
    miss: { state: 'review_due', line: 'Proven in August, 2 of 5 since', sure: 'fairly' },
  },
  {
    id: 'bst', line: 'One right after a walk-through', why: 'You needed the walk-through on 26 Nov, then got one right on your own.', sure: 'unsure', n: 2,
    sources: [
      { id: 's4', day: 'Thu 26 Nov', what: 'Board, delete a node, with the walk-through', kind: 'board', span: 'needed the walk-through on 26 Nov' },
      { id: 's5', day: 'Fri 27 Nov', what: 'Practice, insert and find, right', kind: 'board', span: 'got one right on your own' },
    ],
    check: BST_QS,
    pass: { state: 'practising', line: 'Two right on your own, one to go', sure: 'fairly' },
    miss: { state: 'practising', line: 'One right after a walk-through, one missed today', sure: 'unsure' },
  },
  {
    id: 'arrays', line: '5 of 5 without hints', why: 'Shown on day one, in onboarding, and solved alone on 21 and 27 Nov.', sure: 'sure', n: 7,
    sources: [
      { id: 's6', day: 'Tue 3 Nov', what: 'Onboarding diagnostic, 5 of 5', kind: 'check', span: 'Shown on day one, in onboarding' },
      { id: 's7', day: 'Fri 27 Nov', what: 'Board, two pointers, alone', kind: 'board', span: 'solved alone on 21 and 27 Nov' },
    ],
    check: ARRAY_QS,
    pass: { state: 'proven', line: '7 of 7 without hints', sure: 'sure' },
    miss: { state: 'review_due', line: '5 of 7 without hints', sure: 'fairly' },
  },
  {
    id: 'sched', line: '3 of 5 on the last set', why: 'Your timed set on 25 Nov had three right, and two more right on the next set proves it.', sure: 'unsure', n: 3,
    sources: [
      { id: 's8', day: 'Wed 25 Nov', what: 'Timed set, 3 of 5', kind: 'quiz', span: 'timed set on 25 Nov had three right' },
    ],
    check: SCHED_QS,
    pass: { state: 'proven', line: '5 of 7, two right today', sure: 'fairly' },
    miss: { state: 'practising', line: '3 of 7 across two sets', sure: 'unsure' },
  },
  {
    id: 'git', line: 'You said you’ve done it', why: 'You told me in onboarding that you’ve reviewed pull requests. No check exists for it yet.', sure: 'none', n: 1, say: 'I’ve done it',
    sources: [{ id: 's9', day: 'Tue 3 Nov', what: 'Onboarding, your words', kind: 'chat', span: 'you’ve reviewed pull requests' }],
  },
  {
    id: 'graphs', line: 'Not tested yet', why: 'Starts once Search trees is proven. You’ve skipped the last three Graphs sessions.', sure: 'none', n: 0,
    sources: [{ id: 's10', day: 'Thu 3 Dec', what: 'Your last 3 plans', kind: 'board', span: 'skipped the last three Graphs sessions' }],
    check: GRAPH_QS,
    pass: { state: 'practising', line: 'Two right on a first check', sure: 'unsure' },
    miss: { state: 'not_started', line: 'One check, not yet', sure: 'unsure' },
  },
  {
    id: 'project', line: 'Nothing shipped yet', why: 'A person checks this one: code can’t.', sure: 'none', n: 0, sources: [],
  },
]
export const belief = (id: string) => BELIEFS.find((b) => b.id === id) ?? null

/** A claim the student made in chat (YOU-11): one offer per claim, Later costs nothing. */
export const CLAIM = {
  id: 'heaps', t: 'Heaps', said: '“I already know heaps, skip it.”', when: 'In the dock, yesterday',
  qs: [
    { q: 'In a min-heap, the smallest key sits…', a: ['At the root', 'At a leaf', 'Anywhere'], ok: 0 },
    { q: 'Pushing one key onto a heap of n costs…', a: ['O(1)', 'O(log n)', 'O(n)'], ok: 1 },
    { q: 'Heapsort’s time, worst case:', a: ['O(n²)', 'O(n log n)', 'O(n)'], ok: 1 },
  ] as Q[],
}

/** R-033, R-127: each read only once there's enough to mean something */
export const READS = { sure: { right: 17, total: 22, min: 20 }, solo: { alone: 6, tried: 9, min: 10 } }

/* ── proof by day (YOU-02): 12 weeks ending Fri 4 Dec ── */
export type Branch = 'Data structures' | 'Systems' | 'Building' | 'Interviews'
export const BRANCHES: Branch[] = ['Data structures', 'Systems', 'Building', 'Interviews']
/** the first day shown: Sat 12 Sep 2026 (84 days to Fri 4 Dec) */
const START = new Date(2026, 8, 12)
export const DAYS = 84
export const dayDate = (i: number) => new Date(START.getFullYear(), START.getMonth(), START.getDate() + i)
export const dayLabel = (i: number) => dayDate(i).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
export const shortDay = (i: number) => dayDate(i).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
/** proofs per day (0..4); fixed so it reads the same every time. A rest day is a day off, never a miss. */
export const HEAT: number[] = Array.from({ length: DAYS }, (_, i) => {
  const v = (Math.sin(i * 1.7) + Math.cos(i * 0.6) + 2) * 1.05
  const wd = dayDate(i).getDay()
  const weekend = wd === 0 || wd === 6
  return i < 8 ? 0 : Math.max(0, Math.min(4, Math.round(weekend ? v - 1.6 : v - 0.2)))
})
export const heatBranch = (i: number): Branch => BRANCHES[(i * 7 + 3) % 4]!
const SKILL_BY_BRANCH: Record<Branch, string[]> = {
  'Data structures': ['Arrays', 'Recursion', 'Search trees', 'Hashing'],
  Systems: ['Scheduling', 'Paging', 'Deadlocks'],
  Building: ['Code review', 'Git basics'],
  Interviews: ['Explaining a trade-off', 'Timed sets'],
}
const KINDS = ['2-minute check, no hints', 'Board, solved alone', 'Timed set, right first try', 'Check after a walk-through']
/** what was proven on a day, written by code from the day's count */
export function proofsOn(i: number): { skill: string; what: string; branch: Branch }[] {
  const n = HEAT[i] ?? 0
  const b = heatBranch(i)
  const pool = SKILL_BY_BRANCH[b]
  return Array.from({ length: n }, (_, k) => ({ skill: pool[(i + k) % pool.length]!, what: KINDS[(i + k * 3) % KINDS.length]!, branch: b }))
}
export const totalProofs = () => HEAT.reduce((a, b) => a + b, 0)

/* ── marks (ECO-11): Plux marks, each earned on a real day, opening that day ── */
export interface Mark { id: string; t: string; line: string; icon: string; count: number; lastDay: number | null; src: 'Board' | 'Game' | 'Today' }
export const MARKS: Mark[] = [
  { id: 'first-try', t: 'First try', line: 'No hints, first attempt', icon: 'spark', count: 9, lastDay: 76, src: 'Board' },
  { id: 'clutch', t: 'Clutch', line: 'Right when the odds were under 35%', icon: 'bolt', count: 2, lastDay: 71, src: 'Board' },
  { id: 'level-up', t: 'Level up', line: 'A card reached its next level', icon: 'sprout', count: 3, lastDay: 67, src: 'Board' },
  { id: 'called-it', t: 'Called it', line: 'You said you knew it, then proved it', icon: 'megaphone', count: 1, lastDay: 58, src: 'Board' },
  { id: 'week-kept', t: 'Week kept', line: 'Every proof-day of your week', icon: 'calendar', count: 4, lastDay: 72, src: 'Today' },
  { id: 'comeback', t: 'Comeback', line: 'Back after a slip', icon: 'cycle', count: 1, lastDay: 63, src: 'Today' },
  { id: 'ghost', t: 'Beat your ghost', line: 'A timed set past your own best', icon: 'rocket', count: 0, lastDay: null, src: 'Game' },
]

/* ── what Plux keeps (KNW-33..35): memory_store {paused, active, proposed, older} ── */
export const KEEP_GROUPS = ['Goals', 'About you', 'How you like to learn', 'Coming up', 'This semester', 'Changed'] as const
export type KeepGroup = (typeof KEEP_GROUPS)[number]
export interface Kept {
  id: string
  group: KeepGroup
  fact: string
  /** where it came from, in KNW-33's words */
  from: string
  day: string
  status: 'active' | 'proposed' | 'older'
  sensitive?: boolean
  /** the fact this one replaced, for Changed */
  replaces?: string
}
export const KEPT: Kept[] = [
  { id: 'k1', group: 'Goals', fact: 'Backend at a product company, by August 2027', from: 'You told me, in a chat about placements', day: '3 Nov', status: 'active' },
  { id: 'k2', group: 'About you', fact: '“I want to build the thing, not support it.”', from: 'You told me, during onboarding', day: '3 Nov', status: 'active' },
  { id: 'k10', group: 'About you', fact: 'Hostel wifi drops after 11 pm', from: 'You said it in the dock', day: '19 Nov', status: 'active' },
  { id: 'k3', group: 'How you like to learn', fact: 'After class, about 20 minutes at a time', from: 'From 14 sessions', day: '22 Nov', status: 'active' },
  { id: 'k4', group: 'How you like to learn', fact: 'The walk-through before a tree problem', from: 'From 5 Board sessions', day: '27 Nov', status: 'active' },
  { id: 'k9', group: 'How you like to learn', fact: 'More right before 9 pm: 8 in 10, against 5 in 10 later', from: 'From 40 answers', day: '30 Nov', status: 'active' },
  { id: 'k5', group: 'Coming up', fact: 'CS 201 quiz on Mon 7 Dec', from: 'You told me, in a chat about exams', day: '24 Nov', status: 'active' },
  { id: 'k6', group: 'Coming up', fact: 'A family wedding, 18 to 20 Dec', from: 'You said it in the dock. Personal, so it waits for your yes', day: '28 Nov', status: 'proposed', sensitive: true },
  { id: 'k11', group: 'Coming up', fact: 'Hackathon on 12 Dec, out all day', from: 'You said it in the dock', day: 'today', status: 'proposed' },
  { id: 'k7', group: 'This semester', fact: 'Sem 5: Data structures, Algorithms, Operating systems', from: 'From your timetable', day: '10 Aug', status: 'active' },
  { id: 'k8', group: 'Changed', fact: 'Backend engineer', replaces: 'Data science', from: 'You changed it', day: '3 Nov', status: 'older' },
]
/** the one "still true?" (KNW-35): a fact old enough to ask about */
export const STILL_TRUE = { id: 'k3', ask: 'Still after class, about 20 minutes at a time?', why: 'Your last 6 sessions ran 35 minutes.' }

/* ── the academic record (T198, T199, T205): academic_record {records, credits_done_by_term} ── */
export type Grade = 'AA' | 'AB' | 'BB' | 'BC' | 'CC' | 'CD' | 'DD' | 'FF'
export const GRADES: Grade[] = ['AA', 'AB', 'BB', 'BC', 'CC', 'CD', 'DD', 'FF']
export const GRADE_POINT: Record<Grade, number> = { AA: 10, AB: 9, BB: 8, BC: 7, CC: 6, CD: 5, DD: 4, FF: 0 }
export interface Row {
  id: string
  term: string
  code: string
  t: string
  cr: number
  grade: Grade | null
  /** FF on a first try, cleared later */
  backlog?: boolean
  repeat?: boolean
  source: 'transcript' | 'typed' | 'admin'
  /** revisions, newest first */
  revs: { day: string; was: Grade | null; by: string }[]
}
const row = (term: string, code: string, t: string, cr: number, grade: Grade, source: Row['source'] = 'transcript', extra: Partial<Row> = {}): Row =>
  ({ id: `${term}-${code}`, term, code, t, cr, grade, source, revs: [], ...extra })
export const ROWS: Row[] = [
  row('Sem 1', 'MA 101', 'Calculus', 8, 'BC'), row('Sem 1', 'CS 101', 'Programming', 6, 'AB'), row('Sem 1', 'PH 101', 'Physics', 7, 'BB'),
  row('Sem 2', 'MA 102', 'Linear algebra', 8, 'BB'), row('Sem 2', 'CS 102', 'Data and objects', 6, 'AB'), row('Sem 2', 'EE 101', 'Circuits', 7, 'BC'),
  row('Sem 3', 'CS 199', 'Discrete maths', 8, 'BB'), row('Sem 3', 'HS 201', 'Economics', 6, 'BC'), row('Sem 3', 'MA 201', 'Probability', 7, 'CC', 'transcript', { backlog: true, revs: [{ day: '12 Jun', was: 'FF', by: 'Summer term, cleared' }] }),
  row('Sem 4', 'CS 299', 'Software lab', 8, 'AA'), row('Sem 4', 'CS 204', 'Computer organisation', 7, 'BB'), row('Sem 4', 'OE 1', 'Psychology', 6, 'AB', 'typed'),
]
/** terms with a record; Sem 5 is under way, so it has no grades yet */
export const RECORD_TERMS = ['Sem 1', 'Sem 2', 'Sem 3', 'Sem 4'] as const
/** what a transcript upload reads for a new term (T205): only new or changed rows go to review */
export const IMPORT_READ: { code: string; t: string; cr: number; grade: Grade; note: 'new' | 'changed' | 'unsure'; was?: Grade }[] = [
  { code: 'MA 201', t: 'Probability', cr: 7, grade: 'CC', note: 'unsure' },
  { code: 'OE 1', t: 'Psychology', cr: 6, grade: 'AA', note: 'changed', was: 'AB' },
]
/** credits: Plan's RECORD, by term */
export const CREDITS = { done: RECORD.done, total: RECORD.total, now: 22, perTermAhead: [22, 20, 16] }
/** the programme's rules (T199), each sourced; a rule nobody verified says so */
export const RULES = [
  { t: RULE.t, value: RULE.value, source: RULE.source, verified: RULE.verified },
  { t: 'Minimum credits to graduate', value: '164', source: 'B.Tech regulations 2023, §4.2', verified: true },
  { t: 'A backlog clears in the next summer term', value: 'Summer term', source: 'Academic calendar 2026–27', verified: true },
]
/** what a grade edit moves in the plan (replan {status, version}): shown as a receipt, undoable */
export const REPLAN_LINE = (code: string) => code.startsWith('MA') ? 'Probability review moves a week earlier.' : 'Placement readiness reads 1 point higher; no step moved.'

/* ── rewards (03d, ECO-02/11/12): wallet, chalk, shop with blocked_reason ── */
export const CHALK = ['#f4f1ea', '#f2d27a', '#9fd8c3', '#f3a6a0', '#a9c4f5', '#d8b4f0', '#f6b26b', '#8fe08a', '#7fd4f0', '#f0a8d8', '#ffd700']
export const CHALK_NAME = ['White', 'Butter', 'Mint', 'Coral', 'Sky', 'Lilac', 'Apricot', 'Lime', 'Lagoon', 'Rose', 'Gold']
export const tierAt = (n: number) => 100 * n * n
export function tierOf(total: number) {
  const tier = Math.min(10, Math.floor(Math.sqrt(Math.max(0, total) / 100)))
  const next = tier < 10 ? tierAt(tier + 1) : total
  const from = tierAt(tier)
  return { tier, next, toNext: Math.max(0, next - total), part: tier < 10 ? (total - from) / (next - from) : 1 }
}
export type ItemId = 'hint' | 'second-look' | 'pack' | 'freeze' | 'character' | 'theme'
export interface ShopItem { id: ItemId; t: string; price: number; icon: string; limit?: string; effect: string; where: 'Board' | 'Today' | 'Arena' }
export const SHOP: ShopItem[] = [
  { id: 'hint', t: 'A hint on an optional card', price: 15, icon: 'bulb', limit: 'Hints on cards your goal needs stay free', effect: 'One hint waits on your Tries card', where: 'Board' },
  { id: 'second-look', t: '48 more hours on a quest', price: 40, icon: 'clock', limit: 'Quests only', effect: 'Your Graph sprint ends 48 h later', where: 'Today' },
  { id: 'pack', t: 'An extra bronze pack', price: 150, icon: 'pack', limit: 'One a week', effect: 'A bronze pack waits on Today', where: 'Today' },
  { id: 'freeze', t: 'A streak freeze', price: 200, icon: 'snap', limit: 'Hold at most 2', effect: 'A missed week keeps your streak', where: 'Today' },
  { id: 'theme', t: 'The Slate Board theme', price: 300, icon: 'board', effect: 'The Board draws in Slate', where: 'Board' },
  { id: 'character', t: 'Another interviewer', price: 500, icon: 'user', effect: 'A new interviewer in Arena', where: 'Arena' },
]
/** weeks kept, newest last; the target is proof-days a week (weekly by default, R-196) */
export const WEEKS = { kept: 6, target: 4, thisWeek: 3, freezes: 1, comebacks: 1, best: 6 }

/* ── settings (LANG-01/02, R-046, D3) and the models list (/api/models) ── */
export const LANGS = ['English', 'Hinglish', 'Hindi'] as const
export type Lang = (typeof LANGS)[number]
export const LANG_SAMPLE: Record<Lang, string> = {
  English: 'Your base case is missing, so it never stops. Add it first.',
  Hinglish: 'Base case missing hai, isliye ruk nahi raha. Pehle woh likho.',
  Hindi: 'बेस केस नहीं है, इसलिए यह रुकता नहीं। पहले वह लिखो।',
}
export const TONES = ['Warm', 'Crisp', 'Strict'] as const
export type Tone = (typeof TONES)[number]
export const TONE_SAMPLE: Record<Tone, string> = {
  Warm: 'Close. The base case is the only thing missing.',
  Crisp: 'Base case missing. Add it.',
  Strict: 'No base case, no marks. Add it before anything else.',
}
export const EFFORTS = [
  { id: 'Quick', hint: 'about 2 s' },
  { id: 'Balanced', hint: 'about 5 s' },
  { id: 'Deep', hint: 'about 12 s' },
] as const
export type Effort = (typeof EFFORTS)[number]['id']
/** /api/models: one model means no picker. `?models=3` shows the picker. */
export function listedModels(search = typeof location === 'undefined' ? '' : location.search): string[] {
  return new URLSearchParams(search).get('models') === '3' ? ['Luna', 'Terra', 'Sol'] : ['Luna']
}

/* ── habits (T227, T232): habits.py {opted_in, weeks, line} ── */
export const HABITS = { weeks: 5, line: 'Most of your proof lands Tue and Thu, after 7 pm.' }

/* ── support (T202, T209): verified contacts and campus how-tos ──
 * Tele-MANAS is the real national line. The campus row has no source yet (no student route reads support_data), so it
 * names no place or hours: it says to ask the institute until one exists. */
export const CONTACTS = [
  { t: 'Tele-MANAS', how: 'Call 14416', when: 'Any time, free', source: 'Ministry of Health, verified Nov 2026' },
  { t: 'Campus counselling', how: 'Ask your institute for this', when: 'Hours not on file', source: 'No campus source yet' },
]
/** the how-tos below are examples until your institute's own steps load (more.howtos) */
export const HOWTOS = [
  { id: 'medical-leave', t: 'Ask for medical leave', steps: ['Get a note from the campus hospital', 'Fill the leave form on the portal', 'Email your faculty advisor the form number'], docs: 'Hospital note' },
  { id: 'exam-clash', t: 'Report an exam clash', steps: ['Check both slots on the exam timetable', 'Write to the exam cell with both course codes', 'Keep the reply for the day'], docs: 'Timetable screenshot' },
  { id: 'backlog', t: 'Register for a summer backlog', steps: ['Check the course runs this summer', 'Register on the portal in the first week', 'Pay the per-credit fee'], docs: 'Fee receipt' },
]
/** the lighter week (T202): Plux offers it in chat once, after a hard time; here only its state shows */
export const LIGHTER = { offeredOn: null as string | null }

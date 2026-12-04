/*
 * You, round 3: sample data and one small store every You variant shares.
 * Numbers and rules follow /mvp (economy.ts, you.ts, evidence.ts) and PRD v2 (03d ECO-02/11/12, 03f KNW-33..35,
 * 03 §3.14 YOU-10/11). Everything here is a FIXTURE: no model, no network. The store persists in localStorage so a
 * reload keeps what the student bought, kept, forgot or proved.
 */
import { useSyncExternalStore } from 'react'

export type Proof = 'new' | 'progress' | 'shaky' | 'proven'
export const PROOF_WORD: Record<Proof, string> = { new: 'Not started', progress: 'In progress', shaky: 'Shaky', proven: 'Proven' }
export const PROOF_ORDER: Proof[] = ['new', 'progress', 'shaky', 'proven']

export type Branch = 'Data structures' | 'Systems' | 'Building' | 'Interviews'
export const BRANCHES: Branch[] = ['Data structures', 'Systems', 'Building', 'Interviews']

export interface Belief { id: string; t: string; b: Branch; proof: Proof; line: string; why: string; optional?: boolean }
export const BELIEFS: Belief[] = [
  { id: 'arrays', t: 'Arrays', b: 'Data structures', proof: 'proven', line: 'Two strong passes, one unseen and alone', why: 'Solved alone on 21 Nov and 27 Nov' },
  { id: 'recursion', t: 'Recursion', b: 'Data structures', proof: 'shaky', line: 'Last strong pass 12 days ago', why: 'Missed the base case twice this week' },
  { id: 'trees', t: 'Search trees', b: 'Data structures', proof: 'progress', line: 'One medium pass, with the walk-through', why: 'Needed the walk-through on 26 Nov' },
  { id: 'graphs', t: 'Graphs', b: 'Data structures', proof: 'new', line: 'No evidence yet', why: 'Not tried' },
  { id: 'sched', t: 'Scheduling', b: 'Systems', proof: 'progress', line: '3 of 5 on the last set', why: 'Timed set on 25 Nov' },
  { id: 'sql', t: 'SQL joins', b: 'Systems', proof: 'new', line: 'A grade only: B in the CS 201 quiz', why: 'A grade alone lands In progress with a test-out offered' },
  { id: 'review', t: 'Code review', b: 'Building', proof: 'proven', line: 'Two strong passes', why: 'Studio room on 18 Nov' },
  { id: 'tries', t: 'Tries', b: 'Building', proof: 'new', line: 'Optional: not on your goal’s path', why: 'A deeper card you added', optional: true },
  { id: 'sysd', t: 'System design basics', b: 'Interviews', proof: 'new', line: 'No evidence yet', why: 'Opens after Graphs' },
]

/** The claim's own check: hashing questions (fixture). */
export const CLAIM_QS = [
  { q: 'Two keys land in the same bucket. That is called…', a: ['A collision', 'An overflow', 'A rehash'], ok: 0 },
  { q: 'Average lookup in a well-sized hash table is…', a: ['O(n)', 'O(1)', 'O(log n)'], ok: 1 },
  { q: 'Why resize a hash table as it fills?', a: ['To keep chains short', 'To sort the keys', 'To free memory'], ok: 0 },
]
/** A claim the student made in chat (YOU-11): one offer per claim. */
export const CLAIM = { id: 'hashing', t: 'Hashing', said: '“I already know hashing, skip it.”', when: 'In the dock, yesterday' }

/** Three questions per 60-second check. Sample items, answers marked; a fixture, not a validated check. */
export const CHECK_QS = [
  { q: 'What stops a recursive function from calling itself forever?', a: ['A base case', 'A global counter', 'The compiler'], ok: 0 },
  { q: 'fib(n) calls fib(n-1) and fib(n-2). Without memo, its time is roughly…', a: ['O(n)', 'O(2ⁿ)', 'O(log n)'], ok: 1 },
  { q: 'Which can always be rewritten as a loop with your own stack?', a: ['Any recursion', 'Only tail recursion', 'None'], ok: 0 },
]

export const OBSERVED = [
  { id: 'o1', t: 'You’ve skipped the last three Graphs sessions.', from: 'From your last 3 plans' },
  { id: 'o2', t: 'You ask for the walk-through before trying tree problems.', from: 'From 5 Board sessions' },
  { id: 'o3', t: 'You get more right before 9 pm: 8 in 10, against 5 in 10 later.', from: 'From 40 answers' },
]

export type Section = 'Goals' | 'About you' | 'How you like to learn' | 'Coming up' | 'This semester' | 'Changed'
export const SECTIONS: Section[] = ['Goals', 'About you', 'How you like to learn', 'Coming up', 'This semester', 'Changed']
export interface Kept { id: string; section: Section; fact: string; from: string; state: 'kept' | 'proposed'; checked?: 'true' | 'fixed'; day: number }
export const KEPT: Kept[] = [
  { id: 'k1', section: 'Goals', fact: 'Backend at a product company, by August 2027', from: 'You told me on 3 Nov, in a chat about placements', state: 'kept', day: 33 },
  { id: 'k2', section: 'About you', fact: '“I want to build the thing, not support it.”', from: 'You told me on 3 Nov, during onboarding', state: 'kept', day: 33 },
  { id: 'k3', section: 'How you like to learn', fact: 'After class, about 20 minutes at a time', from: 'From 14 sessions', state: 'kept', day: 52 },
  { id: 'k4', section: 'How you like to learn', fact: 'Likes the walk-through before trying a tree problem', from: 'From 5 Board sessions', state: 'kept', day: 57 },
  { id: 'k9', section: 'How you like to learn', fact: 'More right before 9 pm: 8 in 10, against 5 in 10 later', from: 'From 40 answers', state: 'kept', day: 60 },
  { id: 'k5', section: 'Coming up', fact: 'DS mid-sem on 9 Dec', from: 'You told me on 24 Nov, in a chat about exams', state: 'kept', day: 54 },
  { id: 'k6', section: 'Coming up', fact: 'Sister’s wedding, 18 to 20 Dec', from: 'You said it in the dock on 28 Nov. Sensitive, so it waits for your tap', state: 'proposed', day: 58 },
  { id: 'k7', section: 'This semester', fact: 'Sem 5: OS, Databases and Algorithms', from: 'From the institute calendar', state: 'kept', day: 20 },
  { id: 'k8', section: 'Changed', fact: 'Was: data science. Now: backend', from: 'You changed it on 3 Nov', state: 'kept', day: 33 },
]
/** Something said in chat while the variant is open: lets the page show what Paused and Keep this promise. */
export const INCOMING = { section: 'Coming up' as Section, fact: 'Hackathon on 12 Dec, out all day', from: 'You said it in the dock just now' }

/* ── History (PLAN-06, R-343) ───────────────────────── */
export const PLAN_CHANGES = [
  { id: 'c1', day: 58, what: 'Moved Graphs after Search trees', based: 'You missed two tree checks this week', you: '—', size: 'Small' },
  { id: 'c2', day: 55, what: 'Thursdays get a timed-sets block', based: 'Your quiz scores drop when the clock runs', you: 'You said yes on 25 Nov', size: 'Medium' },
  { id: 'c3', day: 50, what: 'CS 201 now counts toward Databases', based: 'The institute updated the course map', you: '—', size: 'Small' },
  { id: 'c4', day: 33, what: 'Goal changed to Backend engineer', based: 'You changed it', you: 'You chose it on 3 Nov', size: 'Large' },
]
export const OVERRIDE = { what: 'You kept System design in December', cost: 'About 3 h a week more. Graphs moves to January.', when: '28 Nov' }

/** Proof by day for the last 12 weeks (YOU-02). Fixed so it reads the same every time; 0..4 proofs a day. */
export const HEAT: number[] = Array.from({ length: 84 }, (_, i) => {
  const v = (Math.sin(i * 1.7) + Math.cos(i * 0.6) + 2) * 1.05
  const weekend = i % 7 === 5 || i % 7 === 6
  return i < 6 ? 0 : Math.max(0, Math.min(4, Math.round(weekend ? v - 1.6 : v - 0.2)))
})
/** Which branch each day's proofs came from (for the branch filter). */
export const heatBranch = (i: number): Branch => BRANCHES[(i * 7 + 3) % 4]!
export const dayLabel = (i: number) => {
  const d = new Date(2026, 8, 7 + i) // 12 weeks ending 30 Nov 2026
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
}

/** The two reads (R-033, R-127): each shown only once there's enough to mean something. */
export const READS = { sure: { right: 17, total: 22, min: 20 }, solo: { alone: 6, tried: 9, min: 10 } }

/* ── One pages (R-184): one sheet per notebook, downloaded locally ── */
export const ONE_PAGES = [
  { id: 'ds', book: 'Data structures', exam: 'DS mid-sem, 9 Dec', from: 'Your 3 weakest cards and 2 past papers', lines: ['Recursion: always write the base case first', 'BST delete: three cases, the two-child one uses the successor', 'Heaps: sift down is O(log n)'] },
  { id: 'os', book: 'Operating systems', exam: 'OS end-sem, 16 Dec', from: 'Your notes and the deck misses', lines: ['Round robin: quantum too small → too many switches', 'Deadlock needs all four conditions', 'Page fault ≠ error'] },
  { id: 'be', book: 'Backend engineer (goal)', exam: 'No exam; for interviews', from: 'Studio rooms and Board scenes', lines: ['Explain a join with two tiny tables', 'Say the trade-off before the answer'] },
]

/* ── Rewards (ECO-02, ECO-11, ECO-12, R-194) ───────── */
export const STAMPS = [
  { id: 'First try', line: 'No hints, first attempt', src: 'Board' },
  { id: 'Clutch', line: 'Right when the odds were under 35%', src: 'Board' },
  { id: 'Level up', line: 'A card reached its next level', src: 'Board' },
  { id: 'Called it', line: 'You said you knew it, then proved it', src: 'Board' },
  { id: 'Beat your ghost', line: 'A timed set past your own best', src: 'Game' },
  { id: 'Week kept', line: 'Your proof-days, all of them', src: 'Today' },
  { id: 'Comeback', line: 'Back after a slip', src: 'Today' },
] as const
export type StampId = (typeof STAMPS)[number]['id']
/** Where each stamp was last earned: the Board and the Game feed the book. */
export const STAMP_LAST: Record<StampId, string> = {
  'First try': 'Board · Arrays, 27 Nov', Clutch: 'Board · Heaps, 22 Nov', 'Level up': 'Board · Code review, 18 Nov', 'Called it': 'Board · Stacks, 9 Nov',
  'Beat your ghost': 'Game · not yet', 'Week kept': 'Today · week of 23 Nov', Comeback: 'Today · 14 Nov',
}

export type ItemId = 'hint' | 'second-look' | 'pack' | 'freeze' | 'character' | 'theme'
export interface ShopItem { id: ItemId; t: string; price: number; limit?: string; effect: string; where: string }
export const SHOP: ShopItem[] = [
  { id: 'hint', t: 'A hint on an optional card', price: 15, limit: 'Hints on cards your goal needs stay free', effect: 'One hint waits on your Tries card', where: 'Board' },
  { id: 'second-look', t: 'A second look: 48 more hours on a quest', price: 40, limit: 'Quests only', effect: 'Your Graph sprint quest ends 48 h later', where: 'Today' },
  { id: 'pack', t: 'An extra bronze pack', price: 150, limit: 'One a week', effect: 'A bronze pack waits on Today, unopened', where: 'Today' },
  { id: 'freeze', t: 'A streak freeze', price: 200, limit: 'Hold at most 2', effect: 'A missed week keeps your streak', where: 'Today' },
  { id: 'character', t: 'Another role-play character', price: 500, effect: 'A new interviewer in Arena', where: 'Arena' },
  { id: 'theme', t: 'A Board theme or something for Plux to wear', price: 300, effect: 'The Board draws in the Slate theme', where: 'Board' },
]
export const CHALK = ['#f4f1ea', '#f2d27a', '#9fd8c3', '#f3a6a0', '#a9c4f5', '#d8b4f0', '#f6b26b', '#8fe08a', '#7fd4f0', '#f0a8d8', '#ffd700']
export const CHALK_NAME = ['White', 'Butter', 'Mint', 'Coral', 'Sky', 'Lilac', 'Apricot', 'Lime', 'Lagoon', 'Rose', 'Gold']
export const tierAt = (n: number) => 100 * n * n
export function tierOf(total: number) {
  const tier = Math.min(10, Math.floor(Math.sqrt(Math.max(0, total) / 100)))
  const next = tier < 10 ? tierAt(tier + 1) : total
  const from = tierAt(tier)
  return { tier, next, toNext: Math.max(0, next - total), part: tier < 10 ? (total - from) / (next - from) : 1 }
}
/** Points earned per week, last 12 weeks (fixture), for the ledger chart. */
export const EARNED = [20, 45, 60, 30, 85, 70, 40, 95, 110, 60, 75, 90]

/* ── Settings (LANG-01/02, R-046, R-196) ───────────── */
export const LANGS = ['English', 'Hinglish', 'Hindi'] as const
export type Lang = (typeof LANGS)[number]
export const LANG_SAMPLE: Record<Lang, string> = {
  English: 'Your base case is missing, so it never stops. Add it first.',
  Hinglish: 'Base case missing hai, isliye ruk nahi raha. Pehle woh likho.',
  Hindi: 'बेस केस नहीं है, इसलिए यह रुकता नहीं। पहले वह लिखो।',
}
export const EFFORTS = [
  { id: 'Quick', hint: 'usually about 2 s', line: 'Short answers, fast' },
  { id: 'Balanced', hint: 'usually about 5 s', line: 'The default' },
  { id: 'Deep', hint: 'usually about 12 s', line: 'Thinks longer on hard ones' },
] as const
export type Effort = (typeof EFFORTS)[number]['id']

/* ── The store ────────────────────────────────────── */
export interface Change { id: number; t: string; detail?: string; where?: string }
export interface YouState {
  points: number
  spent: number
  stamps: Record<StampId, number>
  freezes: number
  packWeekBought: boolean
  bought: ItemId[]
  /** Effects a purchase put in place, by where they show (the proof the buy did something). */
  hintOnTries: number
  questHours: number
  packWaiting: number
  theme: 'Chalk' | 'Slate'
  beliefs: Record<string, Proof>
  claim: 'open' | 'later' | 'proved' | 'missed'
  kept: Kept[]
  paused: boolean
  pickUps: 'On' | 'Fewer' | 'Off'
  incoming: 'none' | 'proposed' | 'blocked' | 'kept' | 'dropped'
  dismissed: string[]
  corrected: Record<string, string>
  lang: Lang
  effort: Effort
  streakMode: 'Weekly' | 'Daily'
  target: number
  changes: Change[]
  downloaded: string[]
}
const INIT: YouState = {
  points: 340,
  spent: 520,
  stamps: { 'First try': 9, Clutch: 2, 'Level up': 3, 'Called it': 1, 'Beat your ghost': 0, 'Week kept': 4, Comeback: 1 },
  freezes: 1,
  packWeekBought: false,
  bought: [],
  hintOnTries: 0,
  questHours: 6,
  packWaiting: 0,
  theme: 'Chalk',
  beliefs: Object.fromEntries(BELIEFS.map((b) => [b.id, b.proof])),
  claim: 'open',
  kept: KEPT,
  paused: false,
  pickUps: 'On',
  incoming: 'none',
  dismissed: [],
  corrected: {},
  lang: 'English',
  effort: 'Balanced',
  streakMode: 'Weekly',
  target: 4,
  changes: [],
  downloaded: [],
}
const KEY = 'wires.you.r3'
function load(): YouState {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) return { ...INIT, ...(JSON.parse(raw) as Partial<YouState>) }
  } catch { /* private window or blocked storage: start fresh */ }
  return INIT
}
let state: YouState = typeof window === 'undefined' ? INIT : load()
const subs = new Set<() => void>()
let nextId = 1
export function set(fn: (s: YouState) => Partial<YouState>, change?: Omit<Change, 'id'>) {
  const patch = fn(state)
  state = { ...state, ...patch, changes: change ? [{ id: nextId++ + Date.now(), ...change }, ...state.changes].slice(0, 12) : patch.changes ?? state.changes }
  try { localStorage.setItem(KEY, JSON.stringify(state)) } catch { /* fine: the page works without it */ }
  subs.forEach((f) => f())
}
export function resetYou() {
  state = INIT
  try { localStorage.removeItem(KEY) } catch { /* fine */ }
  subs.forEach((f) => f())
}
export function useYou(): YouState {
  return useSyncExternalStore((f) => (subs.add(f), () => subs.delete(f)), () => state, () => INIT)
}
export const lifetime = (s: YouState) => s.points + s.spent

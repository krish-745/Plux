/**
 * Today fixtures for /wires round 3. Copied in spirit from /mvp's rules (deck.ts, rhythm.ts, next.ts, TodayMore.tsx):
 * one sample student aiming at Backend engineer, on a Thursday evening. Nothing here is validated: every number is a
 * fixture, and the screens say so where a number could be read as a claim.
 */

export type Min = number
export const TIMES = [5, 10, 30] as const
export const NEXT_GAP = { minutes: 25, at: '8:30 pm' }

export const STUDENT = {
  aim: 'Backend engineer',
  aimLong: 'Backend at a product company, by August 2027',
  ready: 34,
  toGo: 14,
  journeys: [
    { id: 'sde', t: 'Backend engineer', v: 34, line: 'In focus · 14 skills to go' },
    { id: 'pm', t: 'Product founder', v: 12, line: 'Also open · switch on Plan' },
  ],
  unlock: 'Prove Search trees to open Graphs and Heaps',
  checkpoint: { days: 16, t: 'Checkpoint in 16 days', s: 'End of Sem 5: choose how your journeys share the week' },
}

/** The step, chosen by rule for the minutes you have (HOME-01, HOME-08). `rule` is the why-this line. */
export interface Step { id: string; title: string; why: string; rule: string; card: string; min: number }
export function stepFor(min: number, cap?: number): Step {
  const m = cap ? Math.min(min, cap) : min
  if (m <= 5) return { id: 's5', title: 'Keep your Recursion card', why: 'It fades in 2 days, and Search trees and Graphs both stand on it.', rule: 'Keeps a card from fading', card: 'Recursion', min: 5 }
  if (m <= 15) return { id: 's10', title: 'Finish Search trees', why: 'You’re halfway. One walk-through left, then a 2-minute check.', rule: 'Finishes what you started', card: 'Search trees', min: 10 }
  return { id: 's30', title: 'Start Graphs', why: 'Search trees is close, and Graphs is next on your trail.', rule: 'Next on your trail', card: 'Graphs', min: 30 }
}
export const ALTS: Step[] = [
  { id: 'a1', title: 'Five timed array questions', why: 'Friday’s CS 201 quiz is timed.', rule: 'Practice for Friday’s quiz', card: 'Arrays', min: 5 },
  { id: 'a2', title: 'Teach back Hashing in two lines', why: 'Proven three weeks ago. One check keeps it.', rule: 'Keeps a card from fading', card: 'Hashing', min: 5 },
]
export const ADDON = { t: 'Arrays warm-up', min: 5 }

/* ── the Daily Deck (DLY-01..09): 3 to 5 cards a day, seven kinds ── */
export type Kind = 'recall' | 'teach' | 'chocolate' | 'checkin' | 'insider' | 'quest' | 'recap'
export const KIND_WORD: Record<Kind, string> = { recall: 'Recall', teach: 'Teach it back', chocolate: 'Chocolate problem', checkin: 'Outside check-in', insider: 'Insider', quest: 'Quest', recap: 'Class recap' }
export interface Q { ask: string; options: string[]; right: string }
export interface DeckCard { id: string; kind: Kind; title: string; line: string; q?: Q; source?: string; due?: string; optional?: boolean; retry?: boolean }
export const DECK: DeckCard[] = [
  { id: 'd-mis', kind: 'recall', retry: true, title: 'Recursion', line: 'You missed this on Monday. Asked again, as practice.', q: { ask: 'f(0) = 0 and f(n) = n + f(n − 1). What is f(3)?', options: ['3', '5', '6', 'Don’t know'], right: '6' } },
  { id: 'd-recap', kind: 'recap', title: 'CS 201, today’s lecture', line: 'Heaps, from this morning’s class.', q: { ask: 'In a min-heap, where is the smallest key?', options: ['At a leaf', 'At the root', 'Anywhere', 'Don’t know'], right: 'At the root' } },
  { id: 'd-teach', kind: 'teach', title: 'Hashing', line: 'Two lines, as if to a junior.' },
  { id: 'd-ins', kind: 'insider', title: 'Round one is mostly arrays and trees', line: 'In our 10 past placement papers, 9 opened with one of the two.', source: 'Placement papers, 2022 to 2025' },
  { id: 'd-choc', kind: 'chocolate', optional: true, title: 'A hard one, if you finish early', line: 'Optional. It counts double if you get it.', q: { ask: 'Can you find a cycle in a linked list with O(1) extra space?', options: ['Yes, two pointers', 'No', 'Only if sorted', 'Don’t know'], right: 'Yes, two pointers' } },
  { id: 'd-quest', kind: 'quest', title: 'One mock round before mid-sems', line: 'The coding club runs one on Friday.', due: 'Due 12 Dec' },
  { id: 'd-check', kind: 'checkin', title: 'Did you watch MIT 6.006, lecture 5?', line: 'You planned it on Tuesday.' },
]

/* ── to-dos (TODO-01..04): at most three open from Plux, plus campus, the outside step and your own ── */
export type TodoType = 'plux' | 'campus' | 'outside' | 'own'
export const TYPE_WORD: Record<TodoType, string> = { plux: 'From Plux', campus: 'On campus', outside: 'Outside step', own: 'Yours' }
export interface Todo { id: string; type: TodoType; kind: string; t: string; path?: string[]; source?: string; where: string; when: string; day: string; check: string; qs?: Q[] }
export const TODOS: Todo[] = [
  { id: 'td-lec', type: 'plux', kind: 'Learn', t: 'Read section 6.2 of Open Data Structures, on search trees', path: ['Backend engineer', 'Data structures', 'Search trees'], source: 'Open Data Structures, free', where: 'Anywhere, 20 min', when: 'Before Thursday', day: 'Thu', check: 'A 2-minute check on Search trees', qs: [
    { ask: 'In a search tree, where do smaller keys go?', options: ['Left', 'Right', 'Either side', 'Don’t know'], right: 'Left' },
    { ask: 'Which walk prints a search tree’s keys in sorted order?', options: ['Pre-order', 'In-order', 'Level order', 'Don’t know'], right: 'In-order' },
  ] },
  { id: 'td-prac', type: 'plux', kind: 'Practise', t: 'Do 3 medium graph problems on a practice site', path: ['Backend engineer', 'Data structures', 'Graphs'], source: 'Practice sites list', where: 'Your laptop, 45 min', when: 'This weekend', day: 'Sat', check: 'A 2-minute check on Graphs', qs: [
    { ask: 'BFS on an unweighted graph finds…', options: ['Shortest paths', 'Longest paths', 'A spanning tree only', 'Don’t know'], right: 'Shortest paths' },
    { ask: 'A graph with V nodes stored as an adjacency matrix takes…', options: ['V space', 'V² space', 'E space', 'Don’t know'], right: 'V² space' },
  ] },
  { id: 'td-club', type: 'campus', kind: 'Join', t: 'The coding club’s mock round is on Friday', path: ['Backend engineer', 'Interviews', 'Mock rounds'], source: 'Coding club notice board', where: 'LHC 104, 6 pm', when: 'Friday', day: 'Fri', check: 'Two lines on what they asked' },
  { id: 'td-out', type: 'outside', kind: 'Learn', t: 'Watch MIT 6.006, lecture 5', path: ['Backend engineer', 'Data structures', 'Search trees'], source: 'MIT OpenCourseWare, free', where: 'Binary search trees, 50 min', when: 'Tomorrow', day: 'Fri', check: 'Ticked isn’t tested: a 2-minute check makes it count', qs: [
    { ask: 'A search tree has 8 at the top, 3 to its left, and 6 right of 3. Where does 7 go?', options: ['Left of 6', 'Right of 6', 'Left of 8', 'Don’t know'], right: 'Right of 6' },
  ] },
]
export const SKIP_WHY = ['Not this week', 'Not my goal', 'Already done', 'Something else']

/* ── changes Plux made or proposes (tier 1 applied, tier 2 waits for a yes) ── */
export interface Change { id: string; tier: 'applied' | 'proposed'; what: string; why: string; source: string }
export const CHANGES: Change[] = [
  { id: 'c-graphs', tier: 'applied', what: 'Moved Graphs after Search trees', why: 'You missed two tree checks this week.', source: 'Your checks, Mon and Wed' },
  { id: 'c-timed', tier: 'proposed', what: 'Add a timed-sets block on Thursdays?', why: 'Your quiz scores drop when the clock runs.', source: 'Last 3 quizzes' },
  { id: 'c-cs201', tier: 'applied', what: 'CS 201 now counts toward Databases', why: 'The institute updated the course map.', source: 'Course map, Nov 2026' },
]

/* ── packs (PACK-01..09): charge on proof-days, nothing hidden, nothing expires ── */
export type Tier = 'bronze' | 'silver' | 'gold'
export interface Pack { tier: Tier; word: string; every: string; have: number; need: number; daysLeft: number; contents: string[]; opensOn: string }
export const PACKS: Pack[] = [
  { tier: 'bronze', word: 'Bronze', every: '2 proof-days in 3 days', have: 2, need: 2, daysLeft: 0, contents: ['3 recall cards on your shakiest skills', 'A chocolate problem on Graphs', '20 chalk'], opensOn: 'Graphs' },
  { tier: 'silver', word: 'Silver', every: '4 proof-days in 7 days', have: 2, need: 4, daysLeft: 4, contents: ['A mock round seat in Arena', 'A notebook one-pager on Trees', '60 chalk'], opensOn: 'Search trees' },
  { tier: 'gold', word: 'Gold', every: '12 proof-days in 30 days', have: 7, need: 12, daysLeft: 19, contents: ['A full Studio room', 'A semester one-pager', '200 chalk'], opensOn: 'Heaps' },
]

/* ── the week (ECO-04): proof-days against your own target ── */
export const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] as const
export const TODAY_IDX = 3
export const WEEK = { proofs: 5, days: [0, 2] as number[], target: 4 }

/* ── exams (EXM-02): a countdown only to a real date; a course without one gets asked, once ── */
export const EXAMS = [
  { id: 'cs201', course: 'CS 201', what: 'Quiz: trees and heaps', when: 'Fri 4 Dec', inDays: 3 },
  { id: 'cs210', course: 'CS 210', what: 'Mid-sem', when: 'Mon 14 Dec', inDays: 13 },
]
export const NO_DATE = { id: 'cs205', course: 'CS 205', options: ['Mon 14 Dec', 'Wed 16 Dec', 'Fri 18 Dec', 'Don’t know yet'] }

/* ── continuity (KNW-20..28): one line, chosen by code, shown once ── */
export const CONTINUITY = {
  normal: 'Last time you stopped at the base case. Tonight starts one step after it.',
  comeback: 'Nine days away. Four of your six cards are still fresh.',
  slammed: 'You said this week is slammed. Five minutes a day keeps Recursion.',
  exam: 'Exam week. Only CS 210 revision until Monday.',
}

/* ── weekly reckoning (OUT-13, KNW-25) ── */
export const RECKON = {
  days: ['proof', 'none', 'proof', 'proof', 'none', 'proof', 'none'] as ('proof' | 'none')[],
  planned: 4, proven: 5, provenCards: ['Arrays'],
  changed: ['Moved Graphs after Search trees'],
  pattern: 'You prove most after dinner on Mondays and Wednesdays (3 of 3 times).',
}

/* ── the comeback (CMB-01..03) ── */
export const LAPSE = { gap: 9, line: 6 }
export const WARM = { title: 'Arrays', line: 'One you know. To warm up.', q: { ask: 'What is a[2] if a = [4, 9, 1, 7]?', options: ['4', '9', '1', 'Don’t know'], right: '1' } as Q }
export const GOT_IN_WAY = ['Exams', 'Fest', 'Too hard', 'Lost interest', 'Forgot', 'Other'] as const
/** What each answer does at once. The copy promises exactly what `applyWhy` in today-kit applies. */
export const WHY_EFFECT: Record<string, { say: string; cap: number; deck: number; days: number }> = {
  'Too hard': { say: 'Steps are 5 minutes at most for the next 7 days.', cap: 5, deck: 3, days: 7 },
  Exams: { say: 'Exam weeks now go quiet on their own: 2 cards a day, no new cards.', cap: 10, deck: 2, days: 14 },
  Fest: { say: 'A small Today for 3 days: 3 cards and one 5-minute step.', cap: 5, deck: 3, days: 3 },
  'Lost interest': { say: 'A small Today for 3 days, and your goal is up for a look on Plan.', cap: 5, deck: 3, days: 3 },
  Forgot: { say: 'A small Today for 3 days, and a reminder at your moment, after dinner.', cap: 5, deck: 3, days: 3 },
  Other: { say: 'A small Today for 3 days: 3 cards and one 5-minute step.', cap: 5, deck: 3, days: 3 },
}

export const SLAMMED = { min: 5, slips: ['Graphs starts next week, not this', 'The Saturday practice to-do waits', 'The silver pack charges slower'] }
export const MARKS = { course: 'CS 201 quiz', of: 20 }

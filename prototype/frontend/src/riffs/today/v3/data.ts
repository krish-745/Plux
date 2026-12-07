/**
 * Today riff v2: sample data, shaped like the backend's GET /api/students/{sid}/today (wbs/6.4-unified-backend) and
 * the wires round-3 fixtures. One sample student aiming at Backend engineer, on a Friday evening. Every number is a
 * fixture; nothing here is a claim.
 */

import type { Tint } from '@/mvp/cardArt'

export const DAY = { word: 'Friday', part: 'evening', idx: 4 }
export const TIMES = [5, 10, 30] as const
export const NEXT_GAP = { min: 25, at: '8:30 pm' }

export type Scenario = 'normal' | 'comeback' | 'slammed' | 'exam'
export const SCENARIOS: { id: Scenario; word: string }[] = [
  { id: 'normal', word: 'Normal' },
  { id: 'comeback', word: 'Back after 9 days' },
  { id: 'slammed', word: 'Slammed week' },
  { id: 'exam', word: 'Exam week' },
]

export interface Q { ask: string; options: string[]; right: string; says: string }

/** The step, chosen by rule for the minutes you have (HOME-01, HOME-08). */
export interface Step { id: string; title: string; why: string; rule: string; min: number; /** the live topic id, for the Board and the pack */ topic?: string; /** live: the line under the title (live.ts stepLine) */ line?: string }
export function stepFor(min: number): Step {
  if (min <= 5) return { id: 's5', title: 'Keep your Recursion card', why: 'It fades in 2 days, and Search trees stands on it.', rule: 'Keeps a card from fading', min: 5 }
  if (min <= 15) return { id: 's10', title: 'Finish Search trees', why: 'You’re halfway. One walk-through left, then a 2-minute check.', rule: 'Finishes what you started', min: 10 }
  return { id: 's30', title: 'Start Graphs', why: 'Search trees is close, and Graphs is next on your trail.', rule: 'Next on your trail', min: 30 }
}
export const ALTS: Step[] = [
  { id: 'a1', title: 'Five timed array questions', why: 'Monday’s CS 201 quiz is timed.', rule: 'Practice for Monday’s quiz', min: 5 },
  { id: 'a2', title: 'Teach back Hashing in two lines', why: 'Proven three weeks ago. One check keeps it.', rule: 'Keeps a card from fading', min: 5 },
]

/* ── the Daily Deck (DLY-01..09) ── */
export type Kind = 'step' | 'recall' | 'teach' | 'chocolate' | 'checkin' | 'insider' | 'quest' | 'recap' | 'warm'
/** Each kind is a plain card from the set (src/mvp/PlainCard.tsx): its tint and its devault art (cardArt.ts ART). */
export const KIND: Record<Kind, { word: string; icon: string; art: string; tint: Tint }> = {
  step: { word: 'Your step', icon: 'play', art: 'rocket', tint: 'pis' },
  warm: { word: 'Warm-up', icon: 'cup', art: 'chai', tint: 'paper' },
  recall: { word: 'Recall', icon: 'cycle', art: 'loop', tint: 'lav' },
  recap: { word: 'Class recap', icon: 'book', art: 'book', tint: 'paper' },
  teach: { word: 'Teach it back', icon: 'quotes', art: 'pencil', tint: 'lav' },
  insider: { word: 'Insider', icon: 'megaphone', art: 'megaphone', tint: 'paper' },
  chocolate: { word: 'Hard one', icon: 'bolt', art: 'bolt', tint: 'paper' },
  quest: { word: 'Quest', icon: 'flag', art: 'flag', tint: 'pis' },
  checkin: { word: 'Check-in', icon: 'checked-doc', art: 'exam', tint: 'lav' },
}

export interface Card { id: string; kind: Kind; art?: string; title: string; line: string; q?: Q; source?: string; due?: string; optional?: boolean; /** the topic a quest card adds to the plan (a topic id or its name) */ topic?: string; /** a card from the live deck: its answer is graded by the server */ live?: { questionId: string }; /** the skill it checks, so a miss is filed under it and comes back first when it is due */ skill?: string; /** a saved mistake shown as a reminder: it is dealt just before this card */ before?: string }
export const DECK: Card[] = [
  { id: 'd-mis', kind: 'recall', title: 'Recursion', line: 'You missed this on Monday. Asked again, as practice.', q: { ask: 'f(0) = 0 and f(n) = n + f(n − 1). What is f(3)?', options: ['3', '5', '6', 'Don’t know'], right: '6', says: '3 + 2 + 1 + 0 = 6.' } },
  { id: 'd-recap', kind: 'recap', title: 'CS 201, this morning', line: 'Heaps, from today’s lecture.', q: { ask: 'In a min-heap, where is the smallest key?', options: ['At a leaf', 'At the root', 'Anywhere', 'Don’t know'], right: 'At the root', says: 'Every parent is smaller than its children, so the root wins.' } },
  { id: 'd-teach', kind: 'teach', title: 'Hashing', line: 'Two lines, as if to a junior.' },
  { id: 'd-ins', kind: 'insider', title: 'Round one is mostly arrays and trees', line: '9 of our 10 past placement papers opened with one of the two.', source: 'Placement papers, 2022 to 2025' },
  { id: 'd-quest', kind: 'quest', title: 'One mock round before mid-sems', line: 'The coding club runs one on Saturday.', due: 'Due 12 Dec' },
  { id: 'd-check', kind: 'checkin', title: 'MIT 6.006, lecture 5', line: 'You planned it on Tuesday. Did you watch it?', q: { ask: 'A search tree has 8 at the top, 3 to its left, and 6 right of 3. Where does 7 go?', options: ['Left of 6', 'Right of 6', 'Left of 8', 'Don’t know'], right: 'Right of 6', says: '7 is under 8, over 3, over 6.' } },
  { id: 'd-choc', kind: 'chocolate', optional: true, title: 'A hard one, if you finish early', line: 'Optional. Counts double.', q: { ask: 'Can you find a cycle in a linked list with O(1) extra space?', options: ['Yes, two pointers', 'No', 'Only if sorted', 'Don’t know'], right: 'Yes, two pointers', says: 'A fast and a slow pointer meet inside the cycle.' } },
]
export const EXAM_DECK: Card[] = [
  { id: 'x-1', kind: 'recall', art: 'graph', title: 'Graphs, for CS 210', line: 'Revision only this week.', q: { ask: 'BFS on an unweighted graph finds…', options: ['Shortest paths', 'Longest paths', 'A spanning tree only', 'Don’t know'], right: 'Shortest paths', says: 'It reaches nodes in order of hops.' } },
  { id: 'x-2', kind: 'recall', art: 'stack', title: 'Heaps, for CS 210', line: 'Revision only this week.', q: { ask: 'Insert into a heap of n keys costs…', options: ['O(1)', 'O(log n)', 'O(n)', 'Don’t know'], right: 'O(log n)', says: 'It climbs one level per swap.' } },
]
/** This week's other days, round the wheel with today: Monday to Thursday behind you, the weekend ahead. Sunday meets
 * Monday at the wheel's seam, so the loop reads as the week going round. Sample cards on the same course. */
export type WeekDay = 'Mon' | 'Tue' | 'Wed' | 'Thu' | 'Fri' | 'Sat' | 'Sun'
/** `days`: every day this card stands for (a topic planned twice, days off in a row), for the hover. */
export interface WeekCard { id: string; day: WeekDay; days?: WeekDay[]; kind: Kind; title: string; art: string; topic?: string }
export const WEEK_CARDS: WeekCard[] = [
  { id: 'wk-mon-1', day: 'Mon', kind: 'recap', title: 'CS 201: Arrays', art: 'stack' },
  { id: 'wk-mon-2', day: 'Mon', kind: 'recall', title: 'Recursion', art: 'loop' },
  { id: 'wk-tue-1', day: 'Tue', kind: 'teach', title: 'Recursion', art: 'pencil' },
  { id: 'wk-tue-2', day: 'Tue', kind: 'chocolate', title: 'Arrays', art: 'bolt' },
  { id: 'wk-wed-1', day: 'Wed', kind: 'recap', title: 'CS 201: Search trees', art: 'tree' },
  { id: 'wk-wed-2', day: 'Wed', kind: 'recall', title: 'Arrays', art: 'loop' },
  { id: 'wk-thu-1', day: 'Thu', kind: 'checkin', title: 'Search trees', art: 'exam' },
  { id: 'wk-thu-2', day: 'Thu', kind: 'teach', title: 'Search trees', art: 'tree' },
  { id: 'wk-sat-1', day: 'Sat', kind: 'quest', title: 'Graphs', art: 'graph' },
  { id: 'wk-sat-2', day: 'Sat', kind: 'recall', title: 'Search trees', art: 'loop' },
  { id: 'wk-sun-1', day: 'Sun', kind: 'checkin', title: 'CS 201 practice quiz', art: 'exam' },
  { id: 'wk-sun-2', day: 'Sun', kind: 'warm', title: 'Recursion', art: 'chai' },
]

export const WARM: Card = { id: 'w-arr', kind: 'warm', title: 'Arrays', line: 'One you know, to warm up.', q: { ask: 'What is a[2] if a = [4, 9, 1, 7]?', options: ['4', '9', '1', 'Don’t know'], right: '1', says: 'Counting starts at 0.' } }

/* ── continuity (KNW-20..28): one line, chosen by code ── */
export const CONTINUITY: Record<Scenario, string> = {
  normal: 'You stopped at the base case. Tonight starts one step after it.',
  comeback: 'Nine days away. Four of your six cards are still fresh.',
  slammed: 'You said this week is slammed. Five minutes a day keeps Recursion.',
  exam: 'Exam week. Only CS 210 revision until Monday.',
}

/* ── comeback (CMB-01..03) ── */
export const GOT_IN_WAY = ['Exams', 'Fest', 'Too hard', 'Lost interest', 'Forgot', 'Other'] as const
export const WHY_EFFECT: Record<string, string> = {
  'Too hard': 'Steps are 5 minutes at most for the next 7 days.',
  Exams: 'Exam weeks now go quiet on their own: 2 cards a day, no new ones.',
  Fest: 'A small Today for 3 days: 3 cards and one 5-minute step.',
  'Lost interest': 'A small Today for 3 days, and your goal is up for a look on Plan.',
  Forgot: 'A small Today for 3 days, and a reminder after dinner.',
  Other: 'A small Today for 3 days: 3 cards and one 5-minute step.',
}
export const SLIPS = ['Graphs starts next week, not this one', 'Saturday’s practice to-do waits', 'The silver pack charges slower']

/* ── to-dos (TODO-01..04): at most three from Plux, plus campus, the outside step and your own ── */
export type TodoType = 'plux' | 'campus' | 'outside' | 'own'
export const TYPE_WORD: Record<TodoType, string> = { plux: 'From Plux', campus: 'On campus', outside: 'Outside step', own: 'Yours' }
export interface Todo { id: string; /** the server's to-do id, for a live card */ liveId?: number; /** its status on the server */ liveStatus?: string; type: TodoType; kind: string; t: string; path: string[]; source: string; where: string; when: string; check: string; q?: Q }
export const TODOS: Todo[] = [
  { id: 'td-read', type: 'plux', kind: 'Read', t: 'Section 6.2 of Open Data Structures', path: ['Backend engineer', 'Data structures', 'Search trees'], source: 'Open Data Structures, free', where: 'Anywhere, 20 min', when: 'Before Sunday', check: 'A 2-minute check on Search trees', q: { ask: 'Which walk prints a search tree’s keys in sorted order?', options: ['Pre-order', 'In-order', 'Level order', 'Don’t know'], right: 'In-order', says: 'Left, node, right: smallest first.' } },
  { id: 'td-club', type: 'campus', kind: 'Join', t: 'The coding club’s mock round', path: ['Backend engineer', 'Interviews', 'Mock rounds'], source: 'Coding club notice board', where: 'LHC 104, 6 pm', when: 'Saturday', check: 'Two lines on what they asked' },
  { id: 'td-prac', type: 'plux', kind: 'Practise', t: '3 medium graph problems', path: ['Backend engineer', 'Data structures', 'Graphs'], source: 'Practice sites list', where: 'Your laptop, 45 min', when: 'This weekend', check: 'A 2-minute check on Graphs', q: { ask: 'An adjacency matrix for V nodes takes…', options: ['V space', 'V² space', 'E space', 'Don’t know'], right: 'V² space', says: 'One cell for every pair of nodes.' } },
]
export const SKIP_WHY = ['Not this week', 'Not my goal', 'Already done', 'Something else']

/* ── changes Plux made (applied, with Undo) or asks about (proposed) ── */
export interface Change { id: string; tier: 'applied' | 'proposed'; what: string; why: string; source: string }
export const CHANGES: Change[] = [
  { id: 'c-timed', tier: 'proposed', what: 'A timed-sets block on Thursdays', why: 'Your quiz scores drop when the clock runs.', source: 'Last 3 quizzes' },
  { id: 'c-graphs', tier: 'applied', what: 'Graphs moved after Search trees', why: 'You missed two tree checks this week.', source: 'Your checks, Mon and Wed' },
  { id: 'c-cs201', tier: 'applied', what: 'CS 201 now counts toward Databases', why: 'The institute updated the course map.', source: 'Course map, Nov 2026' },
]

/* ── packs (PACK-01..09): charge on proof-days; nothing hidden, nothing expires ── */
export type Tier = 'bronze' | 'silver' | 'gold'
export interface Pack { tier: Tier; word: string; every: string; have: number; need: number; contents: string[] }
export const PACKS: Pack[] = [
  { tier: 'bronze', word: 'Bronze', every: '2 proof-days in 3 days', have: 2, need: 2, contents: ['3 recall cards on your shakiest skills', 'A hard one on Graphs', '20 chalk'] },
  { tier: 'silver', word: 'Silver', every: '4 proof-days in 7 days', have: 3, need: 4, contents: ['A mock round seat in Arena', 'A one-pager on Trees', '60 chalk'] },
  { tier: 'gold', word: 'Gold', every: '12 proof-days in 30 days', have: 7, need: 12, contents: ['A full Studio room', 'A semester one-pager', '200 chalk'] },
]

/* ── the week (ECO-04, T206): proof-days against your own target, with calendar labels ── */
export const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] as const
export const WEEK = { proofs: 5, proofDays: [0, 2, 3], target: 4, stopMin: 10 }
export const DAY_LABEL: Partial<Record<number, { word: string; kind: 'event' | 'exam' | 'holiday' }>> = {
  5: { word: 'Fest', kind: 'event' },
  6: { word: 'Fest', kind: 'event' },
}

/* ── exams (EXM-02): a countdown only to a real date; a course without one gets asked, once ── */
export const EXAMS = [
  { id: 'cs201', course: 'CS 201', what: 'Quiz: trees and heaps', when: 'Mon 7 Dec', inDays: 3 },
  { id: 'cs210', course: 'CS 210', what: 'Mid-sem', when: 'Mon 14 Dec', inDays: 10 },
]
export const NO_DATE = { course: 'CS 205', options: ['Mon 14 Dec', 'Wed 16 Dec', 'Fri 18 Dec', 'Not published'] }

/* ── weekly reckoning (OUT-13, KNW-25, T227) ── */
export const RECKON = {
  planned: 4, proven: 5,
  changed: 'Graphs moved after Search trees',
  pattern: 'You prove most after dinner on Mondays and Wednesdays, 3 of 3 times.',
}

/* ── campus weather (OUT-12) ── */
export const WEATHER = { title: 'Fest this weekend', line: 'Saturday and Sunday are fest days. Each gets a 5-minute dose.', slips: ['Saturday’s practice to-do moves to Monday', 'The silver pack charges one day later'] }

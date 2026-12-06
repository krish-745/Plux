/**
 * Arena on /mvp (PRD v2 §3.3 MOD-10 to MOD-12, MOCK-01, M3 to M9; §3.14; NB-04). Sample data and the rules code owns:
 * what's offered for the goal, how a timed mock is marked, which answers may be saved afterwards, and the scripted
 * interview the room plays. No model and no microphone: the "voice" is a script (VOX-06, PS §5).
 */
import { proxy } from 'valtio/vanilla'
import type { Criterion, Role } from '@/base/ds/Arena'

/* ---------- What's offered (MOD-11, for the backend engineer goal) ---------- */

export type Kind = 'mock' | 'interview' | 'practice' | 'roleplay'
export interface Room {
  id: string
  kind: Kind
  role: Role
  brief: string
  chips: string[]
  /** MOD-11: offered first, also offered, or only on request (MOD-12). */
  offer: 'first' | 'also' | 'ask'
  mins: number
  /** The part Plux plays, for its step-out line, and the short name on the talk control. */
  as?: [string, string]
}

export const GOAL = 'Backend engineer'
/** MOCK-01: mocks are scheduled before real dates. The window is sample data. */
export const OA = { title: 'Online assessment mock', window: '14 Dec', daysTo: 12, mins: 20, questions: 5 }

export const ROOMS: Room[] = [
  {
    id: 'tech',
    as: ['your interviewer', 'Interviewer'],
    kind: 'interview',
    role: { glyph: 'T', icon: 'servers', kind: 'interviewer', title: 'Technical round', who: 'Backend interviewer at a product company' },
    brief: 'Design a rate limiter out loud. It pushes on trade-offs and on what breaks.',
    chips: ['15 min', 'Voice or text'],
    offer: 'first',
    mins: 15
  },
  {
    id: 'trees',
    kind: 'practice',
    role: { glyph: 'P', icon: 'node-tree', title: 'Practice: trees', who: 'From past papers, hints free' },
    brief: 'Four questions on AVL trees and heaps. Take a nudge whenever you’re stuck.',
    chips: ['About 8 min', 'Hints on'],
    offer: 'first',
    mins: 8
  },
  {
    id: 'viva',
    as: ['your examiner', 'Examiner'],
    kind: 'interview',
    role: { glyph: 'V', icon: 'mic', kind: 'prof', title: 'Project viva', who: 'Asks about the chat app you built' },
    brief: 'Explain one design choice in your own project, then defend it.',
    chips: ['10 min', 'Voice or text'],
    offer: 'also',
    mins: 10
  },
  {
    id: 'pitch',
    as: ['an investor', 'Investor'],
    kind: 'roleplay',
    role: { glyph: '₹', icon: 'rocket', kind: 'investor', title: 'Seed pitch', who: 'An angel who has heard 40 pitches this month' },
    brief: 'Two minutes to pitch, then questions. It ends at 12 turns.',
    chips: ['12 turns', 'Voice or text'],
    offer: 'ask',
    mins: 15
  },
  {
    id: 'prof',
    as: ['the professor', 'Professor'],
    kind: 'roleplay',
    role: { glyph: 'P', icon: 'book', kind: 'prof', title: 'Meet a professor', who: 'Runs a systems lab; you want a summer project' },
    brief: 'Ask for a project in five minutes without wasting theirs.',
    chips: ['12 turns', 'Voice or text'],
    offer: 'ask',
    mins: 10
  }
]
export const roomById = (id: string) => ROOMS.find((r) => r.id === id)

/* ---------- The timed mock (M4): code marks it ---------- */

export interface MockQ {
  id: string
  skill: string
  q: string
  options: string[]
  right: number
  why: string
  source: string
}

export const MOCK: MockQ[] = [
  { id: 'm1', skill: 'Heaps', q: 'Building a binary heap from n unsorted keys, bottom-up, costs', options: ['O(n)', 'O(n log n)', 'O(log n)', 'O(n²)'], right: 0, why: 'Most nodes sit near the leaves and barely move, so the sum is linear.', source: 'Past paper, 2024' },
  { id: 'm2', skill: 'AVL rotations', q: 'Insert 1 into the AVL tree 3 → 2 (2 is the left child). Which fixes it?', options: ['Left rotation at 3', 'Right rotation at 3', 'Left-right at 2', 'Nothing, it’s balanced'], right: 1, why: 'Left-left case: one right rotation at the first unbalanced node, 3.', source: 'Past paper, 2023' },
  { id: 'm3', skill: 'Hashing', q: 'With chaining, a lookup’s expected cost grows with', options: ['The key length only', 'The load factor', 'The table’s age', 'Nothing, always O(1)'], right: 1, why: 'Chains get longer as the table fills, so cost follows n / m.', source: 'Class notes, Lecture 16' },
  { id: 'm4', skill: 'BST delete', q: 'Deleting a BST node with two children, you swap it with', options: ['Its parent', 'The root', 'Its in-order successor', 'Any leaf'], right: 2, why: 'The successor keeps the order and has at most one child.', source: 'Past paper, 2024' },
  { id: 'm5', skill: 'Traversals', q: 'Which traversal of a BST prints the keys in sorted order?', options: ['Pre-order', 'In-order', 'Post-order', 'Level order'], right: 1, why: 'Left, node, right visits smaller keys first.', source: 'Past paper, 2022' }
]

/** EXM-03 "Mock this paper": a timed mock in that paper's format, past-paper items first. */
export const PAPER_MOCK: MockQ[] = [
  { id: 'o1', skill: 'CPU scheduling', q: 'Three jobs arrive at time 0 with bursts of 6, 2 and 4 ms. The average waiting time under SJF is', options: ['2.67 ms', '4.67 ms', '4 ms', '6 ms'], right: 0, why: 'SJF runs 2, 4, 6: waits of 0, 2 and 6, so 8 / 3.', source: 'Past paper, 2024' },
  { id: 'o2', skill: 'CPU scheduling', q: 'Round robin with a very large time quantum behaves like', options: ['SJF', 'FCFS', 'Priority scheduling', 'Shortest remaining time'], right: 1, why: 'Every job finishes inside one quantum, so they simply run in arrival order.', source: 'Past paper, 2022' },
  { id: 'o3', skill: 'Deadlocks', q: 'Taking every lock in one global order prevents deadlock by breaking', options: ['Mutual exclusion', 'Hold and wait', 'No preemption', 'Circular wait'], right: 3, why: 'With one order, no cycle of waiting threads can form.', source: 'Past paper, 2025' },
  { id: 'o4', skill: 'Paging and page faults', q: 'With 4 KB pages, how many bits of an address are the page offset?', options: ['10', '12', '20', '32'], right: 1, why: '4 KB is 2¹² bytes, so 12 bits pick the byte inside the page.', source: 'Past paper, 2023' },
  { id: 'o5', skill: 'Semaphores', q: 'A semaphore set to 1 and wrapped around a critical section gives', options: ['Mutual exclusion', 'Deadlock freedom', 'Fair ordering', 'Nothing on its own'], right: 0, why: 'Only one thread can take the single permit, so only one is inside at a time.', source: 'Past paper, 2025' }
]
export interface MockSet { id: string; title: string; short: string; result: string; mins: number; daysTo: number; window: string; qs: MockQ[] }
/** Which mock a room plays: the OA by default, or a past paper's format (`#arena/mock/os-midsem`). */
export function mockSet(id?: string): MockSet {
  if (id === 'os-midsem') return { id, title: 'OS mid-sem, past-paper format', short: 'mid-sem', result: 'OS mid-sem mock: past-paper format', mins: 25, daysTo: 19, window: 'the mid-sem', qs: PAPER_MOCK }
  return { id: 'oa', title: OA.title, short: 'OA', result: 'OA mock: trees and hashing', mins: OA.mins, daysTo: OA.daysTo, window: OA.window, qs: MOCK }
}

export type Answers = Record<string, number | undefined>
/** Marked by code. A blank counts as wrong. */
export function mark(qs: MockQ[], answers: Answers) {
  const right = qs.filter((q) => answers[q.id] === q.right).map((q) => q.id)
  return { right: right.length, of: qs.length, wrong: qs.filter((q) => !right.includes(q.id)).map((q) => q.id) }
}
/** NB-04: after a mock, only the wrong and the flagged answers offer Save. Never during it. */
export function saveable(qs: MockQ[], answers: Answers, flagged: string[]) {
  const { wrong } = mark(qs, answers)
  return qs.filter((q) => wrong.includes(q.id) || flagged.includes(q.id))
}
/** MOCK-01 / ADP-10: under 60% opens a short sprint on the weakest skill. */
export function sprintFor(qs: MockQ[], answers: Answers) {
  const { right, of, wrong } = mark(qs, answers)
  if (right / of >= 0.6) return null
  const skill = qs.find((q) => q.id === wrong[0])?.skill ?? qs[0]!.skill
  return { skill, days: 4 }
}

/* ---------- Practice with hints (R-034, R-130): free, three rungs, labelled by source ---------- */

export interface PracticeQ extends MockQ {
  hints: [string, string]
}
export const PRACTICE: PracticeQ[] = [
  { ...MOCK[1]!, hints: ['Which side is heavy? That names the case.', 'Left-left: the fix is one rotation, the opposite way, at 3.'] },
  { ...MOCK[0]!, hints: ['Count how far each level’s nodes can sink.', 'Half the nodes are leaves and sink 0. Add the levels up: about 2n.'] },
  { ...MOCK[3]!, hints: ['You need a node that keeps the order and is easy to remove.', 'The smallest key in the right subtree has no left child.'] },
  { ...MOCK[4]!, hints: ['Think of where smaller keys live.', 'Visit left, then the node, then right.'] }
]
export const HINT_RUNGS = ['Nudge', 'Worked step', 'Just show me'] as const

/* ---------- The interview script (M5): what the room plays, turn by turn ---------- */

export interface Exchange {
  /** What the interviewer says. */
  them: string
  /** What the sample student says when they hold to talk (no microphone in the prototype). */
  you: string
}
export const SCRIPT: Exchange[] = [
  { them: 'Design a rate limiter for our public API. Where do you start?', you: 'First, is the limit per user or per API key? And what happens to a request over the limit?' },
  { them: 'Per key, and over the limit we return 429. Keys can be shared by a whole team.', you: 'Then a token bucket per key in Redis, refilled every second, so short bursts are fine.' },
  { them: 'Why a bucket and not a sliding window?', you: 'Sliding window is more exact, I think. The bucket is cheaper and allows bursts.' },
  { them: 'Redis goes down for a minute. What happens?', you: 'Hmm. We could just let requests through? Or keep a small local count on each server.' },
  { them: 'Good. That’s the round. Thanks.', you: '' }
]
/** The reflex lane (§3.4): true whatever the answer was. Never a fact or an opinion. */
export const REFLEX = ['Okay.', 'Achha, okay.', 'Right.', 'Mm, go on.']

/** Each criterion graded 3 times (04 "agreement rule"); "Edge cases" splits, so it doesn't count. */
export const CRITERIA: Criterion[] = [
  { name: 'Problem solving', grades: [3, 3, 4], quote: 'Then a token bucket per key in Redis, refilled every second.', why: 'Picked a real design and placed it.' },
  { name: 'Trade-offs', grades: [2, 2, 2], quote: 'Sliding window is more exact, I think.', why: 'Named the option, not what it costs.' },
  { name: 'Clarity', grades: [3, 3, 3], quote: 'First, is the limit per user or per API key?', why: 'Asked before designing.' },
  { name: 'Edge cases', grades: [1, 3, 4], quote: 'We could just let requests through?', why: 'The three gradings disagree here.' }
]
export const GRADING_STEPS = [
  { label: 'Reading your answers', secs: 1 },
  { label: 'Grading, 1 of 3', secs: 2 },
  { label: 'Grading, 2 of 3', secs: 2 },
  { label: 'Grading, 3 of 3', secs: 2 },
  { label: 'Checking they agree', secs: 1 }
]

/* ---------- Results the student has (sample) plus what this session adds ---------- */

export interface ArenaResult {
  id: string
  room: string
  title: string
  when: string
  state: 'done' | 'grading' | 'split'
  agreed?: string
  level?: number
}

export const arena = proxy({
  results: [
    { id: 'r1', room: 'tech', title: 'Technical round: URL shortener', when: 'Last Tuesday', state: 'done', agreed: 'Solid on 3 of 4', level: 3 },
    { id: 'r2', room: 'oa', title: 'OA mock: arrays', when: '9 days ago', state: 'done', agreed: '4 of 5 right', level: 3 },
    { id: 'r3', room: 'viva', title: 'Project viva', when: '2 weeks ago', state: 'split', agreed: 'Split' }
  ] as ArenaResult[],
  /** Every practice answer, with how many hints it took (R-127: You's solo rate reads this log, nothing else). The
   *  first 19 are sample history; the practice room appends to it. */
  tries: Array.from({ length: 19 }, (_, i) => ({ ok: i % 4 !== 3, hints: i % 5 === 1 || i % 7 === 2 ? 1 : 0 })) as { ok: boolean; hints: number }[]
})
/** R-127 and AIR-05: solved alone over attempted, from the log. */
export const solo = (tries = arena.tries) => ({ alone: tries.filter((t) => t.ok && !t.hints).length, tried: tries.length })

export function addResult(r: Omit<ArenaResult, 'id' | 'when'>) {
  arena.results.unshift({ ...r, id: `r${Date.now()}`, when: 'Just now' })
}

/* ---------- Each room's own script and rubric (M5 to M8). Rooms without one use the technical round's ---------- */

export interface Session {
  topic: string
  script: Exchange[]
  criteria: Criterion[]
}
export const SESSIONS: Record<string, Session> = {
  tech: { topic: 'rate limiter', script: SCRIPT, criteria: CRITERIA },
  viva: {
    topic: 'your chat app',
    script: [
      { them: 'Tell me one design choice in your chat app you’d defend.', you: 'I used WebSockets instead of polling, so messages arrive in under a second.' },
      { them: 'What did that cost you?', you: 'Each connection stays open, so the server holds more memory per user.' },
      { them: 'How many users before that hurts?', you: 'I didn’t measure it. Maybe a few thousand on one box?' },
      { them: 'Fair. That’s the viva. Thanks.', you: '' }
    ],
    criteria: [
      { name: 'Owns the choice', grades: [3, 3, 3], quote: 'I used WebSockets instead of polling.', why: 'Named it and the reason.' },
      { name: 'Knows the cost', grades: [3, 2, 3], quote: 'Each connection stays open.', why: 'Said what it costs, in plain terms.' },
      { name: 'Numbers', grades: [1, 1, 2], quote: 'I didn’t measure it.', why: 'No measurement behind the guess.' }
    ]
  },
  pitch: {
    topic: 'seed pitch',
    script: [
      { them: 'You have two minutes. What are you building?', you: 'A study buddy that plans your week around your real exam dates.' },
      { them: 'Who pays for it?', you: 'Students, about a hundred rupees a month. Maybe colleges later.' },
      { them: 'Why won’t a big app just copy you?', you: 'Hmm. We know each college’s calendar and syllabus, and that takes time to build.' },
      { them: 'Okay. I’ve heard enough. Thank you.', you: '' }
    ],
    criteria: [
      { name: 'The problem', grades: [3, 3, 4], quote: 'Plans your week around your real exam dates.', why: 'One sentence, and specific.' },
      { name: 'Who pays', grades: [2, 2, 3], quote: 'About a hundred rupees a month.', why: 'A price, no proof anyone pays it.' },
      { name: 'The moat', grades: [1, 3, 3], quote: 'That takes time to build.', why: 'The three gradings disagree here.' }
    ]
  },
  prof: {
    topic: 'a summer project',
    script: [
      { them: 'You wanted to talk about a project. Go ahead.', you: 'I read your paper on cache-aware scheduling and want to try it on ARM boards.' },
      { them: 'What would you do in the first two weeks?', you: 'Reproduce your main graph on one board, then change one thing.' },
      { them: 'And if it doesn’t reproduce?', you: 'Then that’s my first finding, and I’d write down why.' },
      { them: 'Good. Send me a one-page plan.', you: '' }
    ],
    criteria: [
      { name: 'Did the reading', grades: [3, 4, 3], quote: 'I read your paper on cache-aware scheduling.', why: 'Named the work, not a field.' },
      { name: 'A first step', grades: [3, 3, 3], quote: 'Reproduce your main graph on one board.', why: 'Small and checkable.' },
      { name: 'Handles a no', grades: [3, 3, 4], quote: 'Then that’s my first finding.', why: 'Turned a failure into a result.' }
    ]
  },
  customer: {
    topic: 'a canteen owner',
    /* the owner lets the facts out one at a time, each in answer to a question about what really happens */
    script: [
      { them: 'Hello, I run the canteen. You wanted to ask me a few things?', you: 'Thanks for your time. Can you walk me through your last lunch rush?' },
      { them: 'Lunch is chaos. From 1 to 1:30 the queue runs out the door, and half the people leave.', you: 'You said half leave. Tell me more, what happened the last time?' },
      { them: 'Last Tuesday I counted about 40 who walked off. Then at 3 I throw away a tray of unsold samosas.', you: 'How much goes unsold in a week, and what does it cost you?' },
      { them: 'Around 15 plates a day, so maybe 4,000 rupees a month. Supplier prices went up 12 percent too.', you: 'How do people pay, and how do you track the sales?' },
      { them: 'Mostly UPI now, but I still count cash by hand every night. It takes me an hour.', you: 'Who helps you, and where does the day go wrong for them?' },
      { them: 'Two boys on the counter. One quit last month because the rush is too much.', you: 'That helps a lot. Is there anything else I should have asked?' },
      { them: 'No, that is the whole picture. Come back when you have something to show.', you: '' }
    ],
    criteria: [
      { name: 'Asks about the past', grades: [3, 4, 3], quote: 'Walk me through your last lunch rush.', why: 'Asked what happened, not what they might do.' },
      { name: 'Follows up', grades: [3, 3, 4], quote: 'You said half leave. Tell me more.', why: 'Used their words to dig in.' },
      { name: 'Gets numbers', grades: [2, 3, 3], quote: 'How much goes unsold in a week?', why: 'Got a count and a cost.' }
    ]
  }
}
export const sessionOf = (id: string) => SESSIONS[id] ?? SESSIONS.tech!

/**
 * Dev-only worst-case data for Fork A's new parts (break-ui). `?dev&data=worst|empty|one` swaps the data at the
 * boundary; nothing here ships to a student, and the flag is read from the URL, never saved.
 */
import type { TrayItem } from './tray'

export type DevData = 'demo' | 'worst' | 'empty' | 'one'
export function devData(search = typeof location === 'undefined' ? '' : location.search): DevData {
  const q = new URLSearchParams(search)
  if (!q.has('dev')) return 'demo'
  const d = q.get('data')
  return d === 'worst' || d === 'empty' || d === 'one' ? d : 'demo'
}

/** Switches the dev fixture at the URL boundary and reloads so every store re-seeds cleanly. */
export function setDevData(d: DevData) {
  if (typeof location === 'undefined') return
  const u = new URL(location.href)
  if (d === 'demo') u.searchParams.delete('data')
  else u.searchParams.set('data', d)
  location.href = u.toString()
  location.reload()
}

/** Long course names, Hindi, a missing reason, a long unbroken token, and every state at once. */
export const WORST_TRAY: TrayItem[] = [
  { id: 'w1', kind: 'plan', title: 'I moved Introduction to Probability, Statistics and Stochastic Processes for Engineers up to Sem 5', why: 'You said quant research, and the first round tests expectation, variance and conditional probability before anything else.', state: 'waiting' },
  { id: 'w2', kind: 'plan', title: 'डेटा संरचनाएँ: रिव्यू आज रात', why: 'अगस्त में सिद्ध, तब से 4 में से 2 सही।', state: 'waiting' },
  { id: 'w3', kind: 'notebook', title: 'Shorter summary', why: '', state: 'done' },
  { id: 'w4', kind: 'memory', title: 'Kept: mid-sem on 9 Dec (CS201/CS204/MA202/HS101-SupplementaryExaminationWindow)', why: 'You said it in the dock', state: 'done' },
  { id: 'w5', kind: 'plan', title: 'OS sprint', why: 'The mid-sem is in 19 days.', state: 'undone' },
  { id: 'w6', kind: 'plan', title: 'Recursion review moved to tonight', why: '2 of 4 right since August.', state: 'settled', said: 'You approved' },
  ...Array.from({ length: 9 }, (_, i): TrayItem => ({ id: `wx${i}`, kind: 'plan', title: `Review ${['Graphs', 'Heaps', 'Hashing', 'Tries', 'DP', 'Greedy', 'Sorting', 'Joins', 'Indexes'][i]} tonight`, why: `${i + 1} of ${i + 3} right since October.`, state: 'done' }))
]

/** You's worst case: long course names, Hindi, a claim, a missing evidence line, and huge counts. */
export const WORST_SKILLS = [
  { id: 'w-prob', t: 'Introduction to Probability, Statistics and Stochastic Processes for Engineers', proof: 'proven', ev: '12 of 12 without hints. Strong evidence.' },
  { id: 'w-hi', t: 'डेटा संरचनाएँ और एल्गोरिदम', proof: 'fading', ev: 'अगस्त में सिद्ध, तब से 4 में से 2 सही' },
  { id: 'w-claim', t: 'Recursion', proof: 'claimed', ev: '' },
  { id: 'w-1', t: 'Go', proof: 'practising', ev: '1 of 1 right, 0 with a hint' },
  { id: 'w-new', t: 'Distributed systems: consensus, replication and the CAP theorem in practice', proof: 'new', ev: '' },
  { id: 'w-big', t: 'Arrays', proof: 'proven', ev: '1,284 of 1,301 without hints. Strong evidence.' }
] as const
export const WORST_MEMORY = [
  { id: 'wm1', section: 'Goals', fact: 'Quant researcher at a proprietary trading firm in Mumbai, Singapore or London, by the end of the 2027 placement season', from: 'You told me on 3 Nov, in a chat about placements and what the first rounds look like', state: 'kept' },
  { id: 'wm2', section: 'Coming up', fact: 'बहन की शादी, 18 से 20 दिसंबर', from: 'You said it in the dock on 28 Nov', state: 'proposed' },
  { id: 'wm3', section: 'About you', fact: 'J', from: 'From 1 session', state: 'kept' },
  { id: 'wm4', section: 'This semester', fact: 'CS201/CS204/MA202/HS101-SupplementaryExaminationWindow', from: 'From the institute calendar', state: 'kept' }
] as const

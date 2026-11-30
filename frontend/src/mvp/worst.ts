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

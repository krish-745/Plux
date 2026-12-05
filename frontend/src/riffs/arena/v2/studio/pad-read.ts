/**
 * Studio Pad (M23 written answer, M7): the question per goal, and what code reads off the page. Pure and offline.
 *
 *   roleOf     what a paragraph is doing, read live for the margin: the first opens, the last decides (or closes), the
 *              ones between argue for, against, or both, by the words that show it.
 *   padReport  the five code checks the report card lists (STU-02): the word limit, the shape (an opening, a body, a
 *              close), and coverage of what the question asks (a case for, a case against, a decision at the end).
 *
 * Content feedback comes after the code score and stays Practised (E8): `feedback` is a fixed recipe on the same reads.
 */
import { paragraphs, words } from '@/mvp/studio'
import type { GoalId } from '../data'

export interface PadQuestion { q: string; marks: number; min: number; max: number; why: string; plux: string }

export const PAD_QS: Record<GoalId, PadQuestion> = {
  backend: {
    q: 'A team of four is building its first product. Should it start with microservices? Argue both sides, then decide.',
    marks: 10, min: 120, max: 150,
    why: 'your OA',
    plux: 'Your OA asks you to defend a design choice in writing. This is that, in 150 words.',
  },
  quant: {
    q: 'Should a trading desk trust a model it can’t explain? Argue both sides, then decide.',
    marks: 10, min: 120, max: 150,
    why: 'the Quant test',
    plux: 'The Quant test’s written round wants a view and its risks. Take one in 150 words.',
  },
  founder: {
    q: 'Should a first-time founder charge customers from day one? Argue both sides, then decide.',
    marks: 10, min: 120, max: 150,
    why: 'the incubation interview',
    plux: 'The incubation panel reads a one-page answer before they meet you. This is the page.',
  },
}

const FOR = ['in favour', 'help', 'helps', 'benefit', 'advantage', 'good for', 'lets', 'allows', 'faster', 'easier', 'because']
const AGAINST = ['against', 'however', 'but', 'cost', 'costs', 'burden', 'risk', 'risky', 'slower', 'harder', 'complex', 'overhead', 'downside']
const DECIDE = ['therefore', 'so i', 'so we', 'overall', 'i would', 'i’d', "i'd", 'decide', 'conclude', 'should', 'on balance', 'my call', 'in the end']

const has = (text: string, list: string[]) => {
  const low = ` ${text.toLowerCase().replace(/[.,;:!?()]/g, ' ')} `
  return list.some((w) => low.includes(` ${w} `))
}

export type Role = 'opening' | 'for' | 'against' | 'both' | 'point' | 'decision' | 'close'
export const ROLE_WORD: Record<Role, string> = {
  opening: 'Opening', for: 'For', against: 'Against', both: 'Both sides', point: 'A point', decision: 'Decision', close: 'Close',
}

/** What each paragraph is doing, in order. One paragraph is an opening still being written. */
export function roles(text: string): Role[] {
  const ps = paragraphs(text)
  return ps.map((p, i) => {
    if (i === 0) return 'opening'
    const last = i === ps.length - 1 && ps.length >= 3
    if (last && has(p, DECIDE)) return 'decision'
    const f = has(p, FOR), a = has(p, AGAINST)
    /* a last paragraph still arguing a side is that side (the student may not be done); with no side, it's a close */
    return f && a ? 'both' : f ? 'for' : a ? 'against' : last ? 'close' : 'point'
  })
}

export interface PadCheck { id: string; label: string; pass: boolean; note?: string; tried: boolean; where: 'count' | number }

/** The five checks, each with its place on the page: the tally, or the paragraph it reads (its index). */
export function padReport(text: string, q: PadQuestion): PadCheck[] {
  const n = words(text)
  const ps = paragraphs(text)
  const rs = roles(text)
  const tried = n > 0
  const forAt = rs.findIndex((r) => r === 'for' || r === 'both')
  const againstAt = rs.findIndex((r) => r === 'against' || r === 'both')
  const decideAt = rs.lastIndexOf('decision')
  return [
    { id: 'limit', label: `${q.min} to ${q.max} words`, pass: n >= q.min && n <= q.max, note: `${n} words`, tried, where: 'count' },
    { id: 'shape', label: 'An opening, a body and a close', pass: ps.length >= 3, note: `${ps.length} ${ps.length === 1 ? 'paragraph' : 'paragraphs'}`, tried, where: 0 },
    { id: 'for', label: 'A case for', pass: forAt > 0, note: forAt > 0 ? `Paragraph ${forAt + 1}` : 'Not found in the body', tried, where: Math.max(forAt, 1) },
    { id: 'against', label: 'A case against', pass: againstAt > 0, note: againstAt > 0 ? `Paragraph ${againstAt + 1}` : 'Not found in the body', tried, where: Math.max(againstAt, 1) },
    { id: 'decide', label: 'A decision at the end', pass: decideAt >= 2, note: decideAt >= 2 ? 'Last paragraph' : 'Looked for in the last paragraph', tried, where: Math.max(ps.length - 1, 0) },
  ]
}

/** The content read, after the score (E8): Practised. The student's own words are quoted back. */
export function feedback(text: string, checks: PadCheck[]) {
  const ps = paragraphs(text)
  const lastFirst = (ps.at(-1) ?? '').split(/(?<=[.!?])\s/)[0]?.trim()
  const firstLine = (ps[0] ?? '').split(/(?<=[.!?])\s/)[0]?.trim()
  const pass = (id: string) => checks.find((c) => c.id === id)?.pass
  const both = pass('for') && pass('against')
  return [
    {
      label: 'Weighs both sides', level: both ? 3 : pass('for') || pass('against') ? 2 : 1, practised: true,
      quote: firstLine && firstLine.length < 160 ? firstLine : undefined,
      feedback: both ? 'Both sides are there. Give the side you reject one real cost, in a number if you can.' : 'One side carries the answer. Give the other side its strongest case before you decide.',
    },
    {
      label: 'Lands a decision', level: pass('decide') ? 3 : 1, practised: true,
      quote: pass('decide') && lastFirst && lastFirst.length < 160 ? lastFirst : undefined,
      feedback: pass('decide') ? 'You decide, and say so. Add the one condition that would change your mind.' : 'The last paragraph should say what you’d do. Start it with your call, then the reason.',
    },
  ]
}

/**
 * How Home picks the one next step (HOME-09), in code, never by a model. The adaptation wing owns tuning this; the
 * order is the PRD's: a sprint deadline in reach, then a review about to lapse, then the card that unblocks the most
 * others, then (while exploring) a card shared between journeys, then the leading journey's next card. Always filtered
 * to the minutes available.
 */
import { PERSONAS, activeBranches, journey, type Proof, type Skill } from '@/base/journey'
import { MIDSEM, daysToExam, phaseOn } from './calendar'
import { isOn, log } from './log'
import { prefs } from './prefs'

export type Why = 'sprint' | 'review' | 'unblocks' | 'shared' | 'next'
export interface Candidate { id: string; t: string; proof: Proof; ev: string; sprintIn?: number; unblocks: number; shared: boolean }
export interface Pick extends Candidate { why: Why; minutes: number }

const RANK: Record<Why, number> = { sprint: 0, review: 1, unblocks: 2, shared: 3, next: 4 }
/** One plain line saying which rule chose it, so the student can see why (PRN-07). */
export const RULE_WORD: Record<Why, string> = {
  sprint: 'An exam is close, so exam cards come first.',
  review: 'A card about to fade comes before new ones.',
  unblocks: 'This one opens the most other cards.',
  shared: 'You’re exploring, and this one counts for both journeys.',
  next: 'The next card on your leading journey.'
}

/** A new card needs a real lesson, so it doesn't fit five minutes; one question on a started card does. */
export const fits = (c: Candidate, minutes: number) => minutes >= 10 || c.proof === 'fading' || c.proof === 'practising'

export function whyOf(c: Candidate, exploring: boolean): Why | null {
  if (c.proof === 'proven') return null
  if (c.sprintIn !== undefined && c.sprintIn > 0 && c.sprintIn <= 10) return 'sprint'
  if (c.proof === 'fading') return 'review'
  if (c.unblocks > 0) return 'unblocks'
  if (exploring && c.shared) return 'shared'
  return 'next'
}

/** Ranked, best first. Ties keep the order the cards come in, which is the plan's order. */
export function rank(cands: Candidate[], minutes: number, exploring: boolean): Pick[] {
  return cands
    .map((c, i) => ({ c, i, why: whyOf(c, exploring) }))
    .filter((x): x is { c: Candidate; i: number; why: Why } => x.why !== null && fits(x.c, minutes))
    .sort((a, b) => RANK[a.why] - RANK[b.why] || (a.why === 'unblocks' ? b.c.unblocks - a.c.unblocks : 0) || (a.c.proof === 'practising' ? -1 : 0) - (b.c.proof === 'practising' ? -1 : 0) || a.i - b.i)
    .map(({ c, why }) => ({ ...c, why, minutes }))
}

/** The current student's cards as candidates, read off the journey store, the calendar and the change log. */
export function candidates(): Candidate[] {
  const me = journey.personaId
  const other = me === 'sde' ? 'pm' : 'sde'
  const theirs = new Set(PERSONAS[other].branches.flatMap((b) => b.skills.map((s) => s.t)))
  const branches = activeBranches()
  const sprinting = me === 'sde' && (phaseOn(log.today) === 'sprint' || isOn('os-sprint'))
  return branches.flatMap((b) => {
    const blocked = branches.filter((x) => x.needs?.includes(b.id)).flatMap((x) => x.skills).length
    return b.skills.map((s: Skill) => ({
      id: s.id,
      t: s.t,
      proof: s.proof,
      ev: s.ev,
      sprintIn: sprinting && s.id === MIDSEM.card ? daysToExam(log.today) : undefined,
      // Only cards not yet started hold the others back; a started one is already on its way.
      unblocks: s.proof === 'new' ? blocked : 0,
      shared: theirs.has(s.t)
    }))
  })
}

/** Exploring means a second planned journey is open (from onboarding) and the Fork hasn't settled it. */
export const exploring = () =>
  prefs.also.some((j) => (j === 'sde' || j === 'pm') && j !== journey.personaId) && !log.changes.some((c) => c.source === 'Your choice at the Sem 5 checkpoint' && !c.title.endsWith('both journeys') && (c.state === 'applied' || c.state === 'approved'))

/** The step as Home shows it. */
export function wordsFor(p: Pick) {
  const short = p.minutes <= 5
  const title =
    p.why === 'sprint' ? `${MIDSEM.t} mid-sem: ${p.t}` : short ? `One question on ${p.t}` : p.why === 'review' ? `Keep your ${p.t} card` : p.why === 'unblocks' ? `${p.t} opens the next branch` : p.why === 'shared' ? `${p.t}, for both journeys` : `Next up: ${p.t}`
  const why =
    p.why === 'sprint' ? `The exam is in ${p.sprintIn} days. ${p.ev}.` : p.why === 'review' ? `${p.ev}. A short review keeps it.` : p.why === 'unblocks' ? `${p.unblocks} cards wait on this branch. ${p.ev}.` : `${p.ev}.`
  return { title, why, cta: `Start · ${p.minutes} min` }
}

/* ── the week (PLAN-04): the same ranking, spread over the days ─────────── */

export interface Session { day: number; picks: Pick[]; minutes: number }
const SIZE: Record<Proof, number> = { new: 30, claimed: 20, practising: 15, fading: 10, proven: 0 }

/**
 * A week of sessions from the ranked cards, within the hours the student gave. A sprint card comes every day; the
 * rest go round in rank order, one or two a day. Pure: same cards and budget, same week.
 */
export function weekPlan(ranked: Pick[], from: number, hours = 6): Session[] {
  const budget = hours * 60
  const sprint = ranked.filter((p) => p.why === 'sprint')
  const rest = ranked.filter((p) => p.why !== 'sprint')
  const days: Session[] = Array.from({ length: 7 }, (_, i) => ({ day: from + i, picks: [], minutes: 0 }))
  let used = 0
  for (const d of days)
    for (const s of sprint) {
      if (used + 20 > budget) break
      d.picks.push({ ...s, minutes: 20 })
      d.minutes += 20
      used += 20
    }
  let i = 0
  for (const p of rest) {
    const m = SIZE[p.proof]
    if (!m || used + m > budget) continue
    let placed = false
    for (let k = 0; k < 7 && !placed; k++) {
      const d = days[(i + k) % 7]!
      if (d.minutes + m <= 60) {
        d.picks.push({ ...p, minutes: m })
        d.minutes += m
        used += m
        placed = true
        i = (i + k + 1) % 7
      }
    }
  }
  return days
}

/** One row of Plan > Today: the slots it covers (in minutes), what to do, and why. */
export interface SlotRow { mins: number[]; id: string; title: string; why: string }
/**
 * Plan > Today (review P2): each slot offers something that fits its length. Five minutes is one question, ten the
 * top step, thirty the top step and then the next new card by name. Slots that still land on the same step share a row.
 */
export function slotRows(cands: Candidate[], slots: number[], exploring: boolean): SlotRow[] {
  const rows: SlotRow[] = []
  let prev: Pick | undefined
  for (const m of slots) {
    const best = rank(cands, m, exploring)[0]
    if (!best) continue
    let row: SlotRow = { mins: [m], id: best.id, title: wordsFor(best).title, why: RULE_WORD[best.why] }
    if (prev && prev.id === best.id && m >= 30) {
      const fresh = rank(cands, m, exploring).find((p) => p.proof === 'new' && p.id !== best.id)
      if (fresh) row = { ...row, title: `${wordsFor(prev).title}, then start ${fresh.t}`, why: `${RULE_WORD[best.why]} The rest of the time opens ${fresh.t}.` }
    }
    const same = rows.find((r) => r.title === row.title)
    if (same) same.mins.push(m)
    else rows.push(row)
    prev = best
  }
  return rows
}

/** The student's next free gap today. Sample data until the timetable feeds it (H-T). */
export const NEXT_GAP = { minutes: 10, at: '2:40' }
/** The time chips on Home's step (H-T); "Other" takes any number of minutes. */
export const TIME_CHIPS = [5, 10, 30] as const

/** What a longer slot adds after the step: the first new card that fits, once there is time for both (H-T). */
export function addOn(ranked: Pick[], chosen: Pick | undefined, minutes: number): Pick | undefined {
  if (!chosen || minutes < 20) return undefined
  const own = chosen.proof === 'new' ? 10 : 5
  if (minutes - own < 10) return undefined
  return ranked.find((r) => r !== chosen && r.proof === 'new')
}

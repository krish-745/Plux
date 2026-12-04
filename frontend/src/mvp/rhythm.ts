/**
 * Today's rhythm on /mvp, the rules (`03d` §1 and §2, `03f` §4.1, `03c`, EXM-02). All code, no model.
 *
 *   Lapse line (CMB-01)      a comeback is a gap at or over the student's own line, never a fixed number of days.
 *   Packs (PACK-01 to 09)    bronze, silver, gold charge on proof-days over 3, 7 and 30 days; contents seeded and listed.
 *   Stop rule (ECO-06)       when the day's minutes are spent, Today says so and offers only "Keep going".
 *   Exam dates (EXM-02)      a countdown only to a real date; a course without one gets asked, once.
 *   Continuity (KNW-20..28)  one line at session start, chosen by code, shown once.
 *   Weekly reckoning (OUT-13, KNW-25)  planned, proven, changed, one pattern from 3 or more instances, "anything outside?".
 *   Campus weather (OUT-12)  "Slammed this week" shrinks the day to a 5-minute dose and names what slips.
 *   Calendar file (REM-01, REM-02)  "Next: {moment}, {mins} minutes?" downloads an .ics. Made in the browser; no network.
 */
import { proxy } from 'valtio/vanilla'
import { activeSkills, journey, type PersonaId, type Skill } from '@/base/journey'
import { MIDSEM, phaseOn } from './calendar'
import { week } from './deck'
import { dayLabel, log } from './log'
import { devData } from './worst'
import { continuityQuiet } from './dock'

const clamp = (n: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, n))
const seed = (s: string) => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7)

/* ── days of the week ─────────────────────────────────── */
/** Day 0 is Thursday 12 November 2026 (log.ts). 0 is Sunday. */
export const dow = (day: number) => (((4 + day) % 7) + 7) % 7
export const DOW_PLURAL = ['Sundays', 'Mondays', 'Tuesdays', 'Wednesdays', 'Thursdays', 'Fridays', 'Saturdays']
/** The Monday that starts the week holding `day`. */
export const weekStart = (day: number) => day - ((dow(day) + 6) % 7)

/* ── proof-day history and the lapse line (CMB-01) ────── */
/** Sample history before this week: a student who works about every other day. `week.days` holds this week's. */
export const history = proxy({ days: [-31, -29, -26, -24, -22, -19, -17, -15, -12, -10, -8, -5] as number[] })
export const allProofDays = () => [...new Set([...history.days, ...week.days])].sort((a, b) => a - b)

/**
 * lapse line = (the student's long gap) + 2, held between 3 and 10 days. The long gap is the second-longest gap between
 * their last 10 proof-days; with fewer than 5 gaps it's (7 ÷ week target, rounded up). The +2, 3 and 10 are admin levers.
 */
export const LAPSE = { plus: 2, min: 3, max: 10 }
export function lapseLine(days: number[], target = week.target) {
  const last = [...new Set(days)].sort((a, b) => a - b).slice(-10)
  const gaps = last.slice(1).map((d, i) => d - last[i]!)
  if (gaps.length < 5) return clamp(Math.ceil(7 / target) + LAPSE.plus, LAPSE.min, LAPSE.max)
  const long = [...gaps].sort((a, b) => b - a)[1]!
  return clamp(long + LAPSE.plus, LAPSE.min, LAPSE.max)
}
/** Days since the last proof-day, not counting exam days or campus-weather days (they count as kept). */
export function gapNow(days: number[], today: number, excused: (d: number) => boolean = excusedDay) {
  const before = days.filter((d) => d < today)
  if (!before.length) return 0
  let gap = 0
  for (let d = Math.max(...before) + 1; d <= today; d++) if (!excused(d)) gap++
  return gap
}
export const excusedDay = (d: number) => phaseOn(d) === 'exam' || weather.days.includes(d)
/** CMB-02: a comeback when the gap reaches the line, and only once a week. Not if they already proved something today. */
export function isComeback(today = log.today, days = allProofDays()) {
  if (days.includes(today)) return false
  if (rhythm.lastComeback !== null && today - rhythm.lastComeback < 7) return false
  return gapNow(days, today) >= lapseLine(days)
}

/* ── the day's budget and the stop rule (ECO-06, ECO-10) ── */
export const rhythm = proxy({
  /** minutes spent today, from the deck and lessons */
  spent: 0,
  /** proofs and points earned today */
  proofs: 0,
  points: 0,
  /** "Keep going" was tapped: Today opens up again, points past here are halved (ECO-10) */
  keepGoing: false,
  lastComeback: null as number | null,
  /** the student's moment for the deck (WHEN-01) and their week target, set in onboarding */
  moment: 'after dinner' as Moment,
  /** the continuity line already shown today (once only, KNW) */
  lineShownOn: null as number | null,
  lineAnswer: null as string | null
})
export const MOMENTS = ['after dinner', 'on the bus', 'before bed', 'between classes', 'after lunch'] as const
export type Moment = (typeof MOMENTS)[number] | (string & {})
/** One finished deck card or check is about a minute and a half; a lesson is its own minutes. */
export function spend(minutes: number, proved = false, points = 0) {
  rhythm.spent += minutes
  if (proved) rhythm.proofs += 1
  const got = rhythm.keepGoing ? Math.floor(points / 2) : points
  rhythm.points += got
  journey.points += got
}
export const dayDone = (budget: number) => rhythm.spent >= budget && !rhythm.keepGoing
export const stopLine = () => `${rhythm.proofs} ${rhythm.proofs === 1 ? 'proof' : 'proofs'}, +${rhythm.points}. That’s the day.`

/* ── packs (PACK-01 to PACK-09) ───────────────────────── */
export type Tier = 'bronze' | 'silver' | 'gold'
export const TIERS: { tier: Tier; every: number; need: number; word: string }[] = [
  { tier: 'bronze', every: 3, need: 2, word: 'Bronze' },
  { tier: 'silver', every: 7, need: 4, word: 'Silver' },
  { tier: 'gold', every: 30, need: 12, word: 'Gold' }
]
export interface Pack {
  id: string
  tier: Tier
  /** the day it charged */
  day: number
  /** listed on long-press, nothing hidden (PACK-05) */
  contents: string[]
  /** the card the tear opens on: an open gap, never something the goal needs to buy (PACK-05) */
  skill: string
  opened?: boolean
}
/** Sample: a bronze pack charged yesterday and waits on the shelf; silver and gold are charging. */
export const packs = proxy({ since: { bronze: -1, silver: -3, gold: -24 } as Record<Tier, number>, shelf: [] as Pack[], seeded: false })

const proofDaysIn = (from: number, to: number, days = allProofDays()) => days.filter((d) => d >= from && d <= to).length
/** How full a charging pack is, 0 to 1, and how many days of its rhythm are left. Proof fills it; the timer sets the rhythm. */
export function chargeOf(tier: Tier, today = log.today, days = allProofDays()) {
  const t = TIERS.find((x) => x.tier === tier)!
  const from = packs.since[tier]
  const have = proofDaysIn(from, today, days)
  return { fill: clamp(have / t.need, 0, 1), have, need: t.need, daysLeft: Math.max(0, from + t.every - today) }
}
/** PACK-06: contents drawn when the pack charges, seeded by student and pack, weighted to the student's open gaps. */
export function contentsOf(tier: Tier, id: string, who: PersonaId = journey.personaId, cards: Skill[] = activeSkills()) {
  const gaps = cards.filter((s) => s.proof !== 'proven' && !s.readOnly)
  const proven = cards.filter((s) => s.proof === 'proven')
  const pick = <T,>(xs: T[], salt: string) => (xs.length ? xs[seed(`${who}${id}${salt}`) % xs.length] : undefined)
  const gap = pick(gaps, 'g') ?? cards[0]!
  const hard = pick(proven, 'p')
  const cosmetic = seed(`${who}${id}c`) % 3 === 0
  const out =
    tier === 'bronze'
      ? [`An insider card on ${gap.t}`, hard ? `A chocolate problem on ${hard.t}` : `A chocolate problem on ${gap.t}`, cosmetic ? 'A card back: night chalk' : 'No cosmetic this time']
      : tier === 'silver'
        ? [`A quest on ${gap.t}`, `An elite insider card on ${gap.t}`, 'A streak freeze', 'A card back: amber foil']
        : ['A boss challenge, mock-round sized', `A foil ${gap.t} card, guaranteed`, 'A special role play', 'A recap of your month']
  return { contents: out, skill: gap.id }
}
/** Charging never pauses, nothing expires, no shelf cap (PACK-07). Call on every open of Today. */
export function chargePacks(today = log.today, days = allProofDays()) {
  if (!packs.seeded) {
    packs.seeded = true
    const d = devData()
    /* break-ui (dev only, `?dev&data=`): 0 packs, 1, or a dozen unopened with long exam and promise data */
    if (d === 'empty') {
      exams.list = []
      followUps.promises = []
      followUps.life = []
      return []
    }
    const n = d === 'worst' ? 12 : 1
    for (let i = 0; i < n; i++) {
      const tier = TIERS[i % 3]!.tier
      const id = `${tier}-${today - 1 - i}`
      packs.shelf.push({ id, tier, day: today - 1 - i, ...contentsOf(tier, id) })
    }
    if (d === 'worst') {
      exams.list = [{ course: 'HS101-SupplementaryExaminationWindow', short: 'Probability, Statistics and Stochastic Processes', t: 'Introduction to Probability, Statistics and Stochastic Processes for Engineers', kind: 'end-sem', day: null }, ...exams.list]
      followUps.promises = [{ id: 'pr-w', what: '8 dynamic programming problems by Sunday', topic: 'dynamic programming', count: 8, due: -1 }]
    }
  }
  for (const t of TIERS) {
    const from = packs.since[t.tier]
    if (today - from >= t.every && proofDaysIn(from, today, days) >= t.need) {
      const id = `${t.tier}-${today}`
      if (!packs.shelf.some((p) => p.id === id)) packs.shelf.push({ id, tier: t.tier, day: today, ...contentsOf(t.tier, id) })
      packs.since[t.tier] = today
    }
  }
  return packs.shelf.filter((p) => !p.opened)
}
export const unopened = () => packs.shelf.filter((p) => !p.opened)
/** PACK-09: in campus weather packs still charge, but don't announce themselves. */
export const packsQuiet = (today = log.today) => phaseOn(today) === 'exam' || weather.on

/* ── exam dates (EXM-02, KNW-20) ──────────────────────── */
export interface Exam {
  course: string
  /** the short name a student says: "DS", "OS" */
  short: string
  t: string
  kind: 'mid-sem' | 'end-sem'
  /** a real date only; null until the calendar or the student gives one */
  day: number | null
  card?: string
  /** KNW-20's answer, how it went, never a mark */
  went?: 'Fine' | 'Shaky' | 'Skip'
}
const EXAMS = (): Exam[] => [
  { course: MIDSEM.course, short: 'OS', t: MIDSEM.t, kind: 'mid-sem', day: MIDSEM.day, card: MIDSEM.card },
  { course: 'CS301', short: 'DS', t: 'Data structures', kind: 'mid-sem', day: null, card: 'bst' }
]
export const exams = proxy({ list: EXAMS() })
/** The next exam with a real date, or null. Never a made-up countdown. */
export function nextExam(today = log.today) {
  return exams.list.filter((e) => e.day !== null && e.day >= today).sort((a, b) => a.day! - b.day!)[0] ?? null
}
export function countdown(e: Exam, today = log.today) {
  const n = e.day! - today
  return n === 0 ? `${e.short} ${e.kind} today` : n === 1 ? `${e.short} ${e.kind} tomorrow` : `${e.short} ${e.kind} in ${n} days`
}
/** The one course that still needs its date asked. */
export const undated = () => exams.list.find((e) => e.day === null) ?? null
/** A date from the student's own picker (yyyy-mm-dd) becomes a day number. */
export function dayFromDate(iso: string) {
  const [y, m, d] = iso.split('-').map(Number)
  if (!y || !m || !d) return null
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(2026, 10, 12)) / 86400000)
}
export function setExamDay(course: string, day: number) {
  const e = exams.list.find((x) => x.course === course)
  if (e) e.day = day
}
/** KNW-20: an exam 1 to 7 days past and not yet asked. */
export const examJustPassed = (today = log.today) => exams.list.find((e) => e.day !== null && today - e.day >= 1 && today - e.day <= 7 && !e.went) ?? null

/* ── the continuity line (KNW-20 to KNW-28) ───────────── */
export interface Promise_ {
  id: string
  /** the student's own words, kept short */
  what: string
  topic: string
  count: number
  due: number
  done?: number
}
export interface LifeEvent {
  id: string
  /** a noun phrase from the student's words, first person flipped: "the hostel move" */
  event: string
  at: number
  sensitive?: boolean
  pickedUp?: boolean
}
/** Sample: the student said "I'll do 3 graph problems by Wednesday" last week, and is shifting hostels this weekend. */
export const followUps = proxy({
  promises: [{ id: 'pr-graphs', what: '3 graph problems by Wednesday', topic: 'graph', count: 3, due: -1 }] as Promise_[],
  life: [{ id: 'le-hostel', event: 'the hostel move', at: 2 }] as LifeEvent[]
})

export type Line =
  | { kind: 'exam'; text: string; chips: string[]; exam: Exam }
  | { kind: 'promise'; text: string; chips: string[]; promise: Promise_ }
  | { kind: 'life'; text: string; chips: string[]; event: LifeEvent }

/** One line, once, by code, in priority: an exam passed, a promise due, a life event. None on a comeback (CMB-03 owns it). */
export function continuityLine(today = log.today, comeback = false): Line | null {
  /* PLX-06: no continuity line within a day of distress language */
  if (comeback || rhythm.lineShownOn === today || continuityQuiet()) return null
  const ex = examJustPassed(today)
  if (ex) {
    const skill = activeSkills().find((s) => s.id === ex.card)?.t ?? ex.t
    return { kind: 'exam', text: `${ex.short} ${ex.kind} is done. How did ${skill} go?`, chips: ['Fine', 'Shaky', 'Skip'], exam: ex }
  }
  const pr = followUps.promises.find((p) => p.due < today && p.done === undefined)
  if (pr) return { kind: 'promise', text: `How many of the ${pr.count} ${pr.topic} problems got done? 0 is a fine answer.`, chips: Array.from({ length: pr.count + 1 }, (_, i) => String(i)), promise: pr }
  const ev = followUps.life.find((e) => !e.pickedUp && today > e.at && today - e.at <= 7)
  if (ev) return { kind: 'life', text: `After ${ev.sensitive ? 'the weekend' : ev.event}, an easy start. One review?`, chips: ['One review', 'Not now'], event: ev }
  return null
}
/** What the answer does, in one line. Any number is weak evidence; never asked twice. */
export function answerLine(line: Line, chip: string, today = log.today): string {
  rhythm.lineShownOn = today
  rhythm.lineAnswer = chip
  if (line.kind === 'exam') {
    line.exam.went = chip as Exam['went']
    const skill = activeSkills().find((s) => s.id === line.exam.card)?.t ?? line.exam.t
    return chip === 'Shaky' ? `Got it, and I won’t keep the marks. ${skill} first this week.` : chip === 'Fine' ? 'Good. The plan moves on.' : 'Skipped. Not asked again.'
  }
  if (line.kind === 'promise') {
    const done = Number(chip)
    line.promise.done = done
    log.memories.push({ id: `m-${line.promise.id}`, persona: journey.personaId, day: today, what: `${done} of ${line.promise.count} ${line.promise.topic} problems`, detail: 'Your own promise, followed up once' })
    if (done >= line.promise.count) return `All ${line.promise.count}. Logged as practice.`
    return `${done} of ${line.promise.count} this week. Keep ${line.promise.count}, or try ${Math.max(1, line.promise.count - 1)}?`
  }
  line.event.pickedUp = true
  return chip === 'One review' ? 'One review it is.' : 'Fine. Today stays light.'
}

/* ── the weekly reckoning (OUT-13, KNW-25, PLX-10) ────── */
/** KNW-25: one pattern from the last 4 weeks, needing 3 or more instances, about days only. Never about the student. */
export function weekPattern(today = log.today, days = allProofDays()) {
  const from = weekStart(today) - 28
  const misses: number[] = Array(7).fill(0)
  for (let d = from; d < weekStart(today); d++) if (!days.includes(d)) misses[dow(d)]!++
  let worst = -1
  for (let i = 0; i < 7; i++) if (misses[i]! >= 3 && (worst < 0 || misses[i]! > misses[worst]!)) worst = i
  if (worst < 0) return null
  return { dow: worst, missed: misses[worst]!, text: `${misses[worst]} of the last 4 ${DOW_PLURAL[worst]} had no deck. Smaller deck on ${DOW_PLURAL[worst]}?` }
}
export function reckoning(today = log.today, days = allProofDays()) {
  const start = weekStart(today) - 7
  const end = start + 6
  const proven = log.changes.filter((c) => c.persona === journey.personaId && c.day >= start && c.day <= end)
  return {
    from: dayLabel(start),
    to: dayLabel(end),
    planned: week.target,
    kept: proofDaysIn(start, end, days),
    changed: proven.length,
    pattern: weekPattern(today, days)
  }
}
export const smallDecks = proxy({ on: [] as number[] })

/* ── campus weather (OUT-12) ──────────────────────────── */
export const weather = proxy({ on: false, days: [] as number[], before: null as number | null })
export const DOSE = 5
export function slammed(today = log.today) {
  weather.on = true
  for (let d = today; d < weekStart(today) + 7; d++) if (!weather.days.includes(d)) weather.days.push(d)
}
export function calmAgain(today = log.today) {
  weather.on = false
  weather.days = weather.days.filter((d) => d < today)
}
/** What slips this week when the storm is on: the plan's next two cards in progress, named. */
export const slips = (cards: Skill[] = activeSkills()) => cards.filter((s) => s.proof === 'new' || s.proof === 'practising').slice(0, 2).map((s) => s.t)

/* ── the calendar file (REM-01, REM-02) ───────────────── */
/** A typed moment ("after the gym") has no clock; its booking defaults to the evening, 19:00. */
const MOMENT_AT: Record<string, number> = { 'after dinner': 21 * 60 + 30, 'on the bus': 8 * 60 + 30, 'before bed': 22 * 60 + 30, 'between classes': 11 * 60 + 30, 'after lunch': 14 * 60 }
const ymd = (day: number) => new Date(Date.UTC(2026, 10, 12) + day * 86400000).toISOString().slice(0, 10).replace(/-/g, '')
const hm = (m: number) => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}${String(m % 60).padStart(2, '0')}00`
/** One event on `day` at the student's moment, linking back to the next question. A new booking replaces the old (same UID). */
export function icsFor(day: number, moment: Moment, minutes: number, link: string) {
  const at = MOMENT_AT[moment] ?? 19 * 60
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Plux//Next session//EN', 'BEGIN:VEVENT', 'UID:plux-next-session', `DTSTAMP:${ymd(day - 1)}T120000`, `DTSTART:${ymd(day)}T${hm(at)}`, `DTEND:${ymd(day)}T${hm(at + minutes)}`, `SUMMARY:Plux: ${minutes} minutes`, `DESCRIPTION:Your next question is waiting. ${link}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n')
}
export function downloadIcs(text: string) {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/calendar' }))
  const a = Object.assign(document.createElement('a'), { href: url, download: 'plux-next.ics' })
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function resetRhythm() {
  Object.assign(rhythm, { spent: 0, proofs: 0, points: 0, keepGoing: false, lastComeback: null, moment: 'after dinner', lineShownOn: null, lineAnswer: null })
  history.days = [-31, -29, -26, -24, -22, -19, -17, -15, -12, -10, -8, -5]
  packs.since = { bronze: -1, silver: -3, gold: -24 }
  packs.shelf = []
  packs.seeded = false
  exams.list = EXAMS()
  followUps.promises = [{ id: 'pr-graphs', what: '3 graph problems by Wednesday', topic: 'graph', count: 3, due: -1 }]
  followUps.life = [{ id: 'le-hostel', event: 'the hostel move', at: 2 }]
  weather.on = false
  weather.days = []
  weather.before = null
  smallDecks.on = []
}

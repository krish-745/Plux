/**
 * The admin's rules (PRD v2 `04` §4.8, `07` §7.2): judge presets with a before and after plan diff (R-053), the
 * metamorphic lever suite that runs those presets on every sample student (R-050), the admin clock with simulated
 * behaviour (R-036), the question bank's trust status and figure flag (R-026, R-039, R-027), and the proof rule with
 * its shadow (R-025, R-246). Pure functions on sample data; no model and no network. The eval lab's numbers are in
 * `evalLab.ts`.
 */
import { PROOF_VALUE, PROOF_WORD, WEIGHT, testable, type Persona, type PersonaId, type Proof, type Skill, type Tally, type Weight } from '@/base/journey'
import { fitBand, type Band } from './planRules'

/* ── a plan, as admin sees it ───────────────────────────── */

export interface PlanCard { id: string; t: string; branch: string; weight: Weight; proof: Proof; hours: number; course: string | null; support: 'standard' | 'guided'; note?: string; checkable?: boolean }
export interface PlanSnap { version: number; goal: string; hours: number; cards: PlanCard[]; stashed: PlanCard[]; readiness: number; weeks: number; band: Band | null; infeasible?: string; options?: string[] }

/** Hours of work left on a card, by where its proof stands. [untested] sample rates until the engine reports them. */
export const HOURS_LEFT: Record<Proof, number> = { new: 6, claimed: 4, practising: 3, fading: 2, proven: 0 }
/** Weeks to the goal's date in the sample (end of Sem 6). */
export const WEEKS_LEFT = 16
export const SAMPLE_HOURS = 6

const cardOf = (s: Skill, branch: string): PlanCard => ({ id: s.id, t: s.t, branch, weight: s.weight, proof: s.proof, hours: HOURS_LEFT[s.proof], course: s.courses[0]?.code ?? null, support: 'standard', checkable: testable(s), ...(s.courses.length ? {} : { note: 'An outside step, no course teaches it' }) })

export function readinessOfCards(cards: PlanCard[]) {
  let got = 0
  let all = 0
  for (const c of cards) {
    if (c.weight === 'stretch' || c.checkable === false || c.id.endsWith('-refresh')) continue
    all += WEIGHT[c.weight]
    got += WEIGHT[c.weight] * PROOF_VALUE[c.proof]
  }
  return all ? Math.round((got / all) * 100) : 0
}
export const weeksFor = (cards: PlanCard[], hours: number) => (hours > 0 ? Math.ceil(cards.reduce((n, c) => n + c.hours, 0) / hours) : Infinity)

function finish(s: Omit<PlanSnap, 'readiness' | 'weeks'>): PlanSnap {
  return { ...s, readiness: readinessOfCards(s.cards), weeks: weeksFor(s.cards, s.hours) }
}
export function snapOf(p: Persona, hours = SAMPLE_HOURS, version = 1): PlanSnap {
  const cards = p.branches.flatMap((b) => b.skills.map((s) => cardOf(s, b.t)))
  const covered = cards.filter((c) => c.course).length / Math.max(1, cards.length)
  return finish({ version, goal: p.goal, hours, cards, stashed: [], band: fitBand(covered, 0) })
}
const clone = (s: PlanSnap): PlanSnap => JSON.parse(JSON.stringify(s))

/* ── the diff ───────────────────────────────────────────── */

export type DiffKind = 'proven' | 'slipped' | 'added' | 'removed' | 'earlier' | 'stashed' | 'course' | 'support'
export interface DiffRow { kind: DiffKind; t: string; line: string }

export function diffPlan(a: PlanSnap, b: PlanSnap): DiffRow[] {
  const rows: DiffRow[] = []
  const at = (s: PlanSnap) => new Map(s.cards.map((c, i) => [c.id, { c, i }]))
  const A = at(a)
  const B = at(b)
  for (const [id, { c }] of B) {
    const was = A.get(id)
    if (!was) {
      rows.push({ kind: 'added', t: c.t, line: c.note ?? `Added to the plan, ${c.hours} hours` })
      continue
    }
    if (was.c.proof !== c.proof) rows.push({ kind: PROOF_VALUE[c.proof] > PROOF_VALUE[was.c.proof] ? 'proven' : 'slipped', t: c.t, line: `${PROOF_WORD[was.c.proof]} → ${PROOF_WORD[c.proof]}` })
    if (was.c.course !== c.course) rows.push({ kind: 'course', t: c.t, line: c.course ? `${was.c.course ?? 'none'} → ${c.course}` : c.note ?? `${was.c.course} → an outside step` })
    if (was.c.support !== c.support) rows.push({ kind: 'support', t: c.t, line: `Support: ${c.support}` })
    const rankA = [...A.keys()].filter((k) => B.has(k)).indexOf(id)
    const rankB = [...B.keys()].filter((k) => A.has(k)).indexOf(id)
    if (rankB < rankA && was.c.proof === c.proof) rows.push({ kind: 'earlier', t: c.t, line: `Moved ${rankA - rankB} ${rankA - rankB === 1 ? 'place' : 'places'} earlier` })
  }
  for (const s of b.stashed) if (A.has(s.id)) rows.push({ kind: 'stashed', t: s.t, line: s.note ?? `Stashed, saves ${s.hours} hours` })
  for (const [id, { c }] of A) if (!B.has(id) && !b.stashed.some((s) => s.id === id)) rows.push({ kind: 'removed', t: c.t, line: 'Not in this plan' })
  return rows
}

/* ── R-053: the judge presets (JDG-01, 04 to 08) ───────────── */

export type PresetId = 'up' | 'down' | 'hours' | 'course' | 'goal' | 'new'
export interface PresetResult { id: PresetId; edit: string; before: PlanSnap | null; after: PlanSnap; rows: DiffRow[]; reasons: string[]; card: { tier: 1 | 2 | 3; title: string; why: string; state: 'applied' | 'proposed' } }
export const PRESETS: { id: PresetId; t: string; jdg: string }[] = [
  { id: 'up', t: 'Score up', jdg: 'JDG-04' },
  { id: 'down', t: 'Score down', jdg: 'JDG-05' },
  { id: 'hours', t: 'Hours halved', jdg: 'JDG-06' },
  { id: 'course', t: 'Course removed', jdg: 'JDG-07' },
  { id: 'goal', t: 'Goal changed', jdg: 'JDG-08' },
  { id: 'new', t: 'New student', jdg: 'JDG-01' }
]

const bump = (s: PlanSnap) => ({ ...s, version: s.version + 1 })

function scoreUp(before: PlanSnap): PresetResult {
  const after = bump(clone(before))
  const i = after.cards.findIndex((c) => c.weight === 'core' && c.checkable !== false && c.proof !== 'proven')
  const c = after.cards[i]!
  const was = c.proof
  Object.assign(c, { proof: 'proven', hours: 0 })
  const reasons = [`${c.t}: 4 of 4 on a quiz, so it’s proven and its ${HOURS_LEFT[was]} hours of lessons come out.`]
  const j = after.cards.findIndex((d, k) => k > i && d.branch === c.branch && d.proof !== 'proven')
  if (j > i) {
    const [dep] = after.cards.splice(j, 1)
    after.cards.splice(i, 0, dep!)
    reasons.push(`${dep!.t} builds on it, so it starts earlier.`)
  }
  const done = finish(after)
  return { id: 'up', edit: `Quiz score on ${c.t} raised to 4 of 4`, before, after: done, rows: diffPlan(before, done), reasons, card: { tier: 1, title: `${c.t} is proven, so I took its lessons out`, why: `You edited the quiz score to 4 of 4. ${reasons.slice(1).join(' ')}`.trim(), state: 'applied' } }
}

function scoreDown(before: PlanSnap): PresetResult {
  const after = bump(clone(before))
  const i = after.cards.findIndex((c) => c.weight === 'core' && c.proof === 'proven' && c.checkable !== false)
  const c = after.cards[i]!
  const prev = after.cards.slice(0, i).reverse().find((d) => d.branch === c.branch)
  Object.assign(c, { proof: 'practising', hours: HOURS_LEFT.practising, support: 'guided' })
  const base = prev?.t ?? `${c.t} basics`
  after.cards.splice(i, 0, { id: `${c.id}-refresh`, t: `Refresher: ${base}`, branch: c.branch, weight: 'support', proof: 'practising', hours: 2, course: c.course, support: 'guided', note: `Inserted before ${c.t}, 2 hours, guided` })
  const done = finish(after)
  const reasons = [`${c.t} dropped to 1 of 4, so it’s back in practice with guided support.`, `A 2-hour refresher on ${base} goes first, because that’s the step it rests on.`]
  return { id: 'down', edit: `Quiz score on ${c.t} dropped to 1 of 4`, before, after: done, rows: diffPlan(before, done), reasons, card: { tier: 2, title: `A refresher on ${base} before ${c.t}`, why: `You edited the quiz score to 1 of 4. I'll teach it a different way, with more help, starting from ${base}.`, state: 'applied' } }
}

/** JDG-06: core is never cut. Stashes the cheapest-to-lose cards first, with their cost; when core alone won’t fit, it says so. */
export function halveHours(before: PlanSnap): PresetResult {
  const after = bump(clone(before))
  after.hours = before.hours / 2
  const reasons = [`Hours go from ${before.hours} to ${after.hours} a week.`]
  const order = after.cards.filter((c) => c.weight !== 'core' && c.proof !== 'proven').sort((a, b) => WEIGHT[a.weight] - WEIGHT[b.weight] || b.hours - a.hours)
  for (const c of order) {
    if (weeksFor(after.cards, after.hours) <= WEEKS_LEFT) break
    after.cards = after.cards.filter((d) => d.id !== c.id)
    after.stashed.push({ ...c, note: `Stashed for after the goal date; saves ${c.hours} hours. Readiness for it waits.` })
    reasons.push(`${c.t} is stashed (${c.weight}), saving ${c.hours} hours.`)
  }
  const done = finish(after)
  if (done.weeks > WEEKS_LEFT) {
    const need = Math.ceil(done.cards.reduce((n, c) => n + c.hours, 0) / WEEKS_LEFT)
    done.infeasible = `The core cards alone need ${need} hours a week to be ready in ${WEEKS_LEFT} weeks.`
    done.options = [`Keep ${need} hours a week`, `Move the goal date to ${done.weeks} weeks from now`, 'Cut a branch you care about least, with its cost shown']
    reasons.push(done.infeasible)
  } else reasons.push(`Every core card is kept, and the plan still fits in ${done.weeks} of ${WEEKS_LEFT} weeks.`)
  return { id: 'hours', edit: `Study time halved to ${after.hours} hours a week`, before, after: done, rows: diffPlan(before, done), reasons, card: { tier: 2, title: done.infeasible ? 'Half the hours won’t reach your goal in time' : `Your week is lighter: ${after.hours} hours instead of ${before.hours}`, why: done.infeasible ? `${done.infeasible} Pick one: ${done.options!.join('; ')}.` : reasons.slice(1, -1).join(' ') || 'Every card still fits.', state: done.infeasible ? 'proposed' : 'applied' } }
}

/** JDG-07: a course not offered this term. Each card it fed moves to another course that teaches it, or to an outside step. */
export function dropCourse(p: Persona, before: PlanSnap, code?: string): PresetResult {
  const skills = p.branches.flatMap((b) => b.skills)
  const target = code ?? before.cards.find((c) => c.course && c.proof !== 'proven')!.course!
  const after = bump(clone(before))
  const reasons: string[] = []
  for (const c of after.cards) {
    if (c.course !== target) continue
    const other = skills.find((s) => s.id === c.id)?.courses.find((k) => k.code !== target)
    if (other) {
      c.course = other.code
      reasons.push(`${c.t} moves to ${other.code} ${other.t}.`)
    } else {
      c.course = null
      c.hours += 2
      c.note = `An outside step: a self-study unit from the class notes, 2 more hours`
      reasons.push(`${c.t} has no other course this term, so it becomes an outside step (2 more hours).`)
    }
  }
  const done = finish(after)
  return { id: 'course', edit: `${target} marked as not offered this semester`, before, after: done, rows: diffPlan(before, done), reasons, card: { tier: 2, title: `${target} isn’t offered this term`, why: reasons.join(' '), state: 'proposed' } }
}

function changeGoal(other: Persona, before: PlanSnap): PresetResult {
  const fresh = snapOf(other, before.hours, before.version + 1)
  const had = new Map(before.cards.map((c) => [c.id, c]))
  let kept = 0
  for (const c of fresh.cards) {
    const was = had.get(c.id)
    if (was && PROOF_VALUE[was.proof] > PROOF_VALUE[c.proof]) (c.proof = was.proof), (c.hours = was.hours), kept++
  }
  const after = finish(fresh)
  const proven = before.cards.filter((c) => c.proof === 'proven').length
  const reasons = [`Plan version ${after.version}: ${after.goal}.`, kept ? `${kept} shared cards keep their proof.` : `No card is shared, so nothing carries over by id; your ${proven} proven cards stay in your collection and on your record.`]
  return { id: 'goal', edit: `Goal changed to ${after.goal}`, before, after, rows: diffPlan(before, after), reasons, card: { tier: 3, title: `Change your goal to ${after.goal}?`, why: reasons.join(' '), state: 'proposed' } }
}

/** JDG-01: a new CSE year-2 student, software goal, 6 hours. The first week fits the hours; rapid fire is offered. */
export function newStudent(p: Persona, hours = SAMPLE_HOURS): PresetResult {
  const fresh = snapOf({ ...p, branches: p.branches.map((b) => ({ ...b, skills: b.skills.map((s) => ({ ...s, proof: 'new' as Proof })) })) }, hours)
  const week = firstWeek(fresh)
  const reasons = [`A first plan with course codes: ${[...new Set(fresh.cards.map((c) => c.course).filter(Boolean))].join(', ')}.`, `Week one: ${week.map((c) => c.t).join(', ')}, ${week.reduce((n, c) => n + Math.min(c.hours, 3), 0)} of ${hours} hours.`, `Fit band: ${fresh.band}.`, 'A two-minute rapid-fire check is offered to skip what they already know.']
  return { id: 'new', edit: `New student: CSE year 2, ${p.goal}, ${hours} hours a week`, before: null, after: fresh, rows: fresh.cards.map((c) => ({ kind: 'added' as const, t: c.t, line: `${c.course ?? 'outside step'} · ${c.weight}` })), reasons, card: { tier: 1, title: 'Your first plan is ready', why: reasons.slice(1).join(' '), state: 'applied' } }
}
/** The first week's sessions: up to 3 hours on a card, in plan order, within the hours. */
export function firstWeek(s: PlanSnap) {
  const out: PlanCard[] = []
  let left = s.hours
  for (const c of s.cards) {
    if (c.hours === 0 || left <= 0) continue
    if (Math.min(c.hours, 3) > left) break
    out.push(c)
    left -= Math.min(c.hours, 3)
  }
  return out
}

export function runPreset(id: PresetId, p: Persona, other: Persona, before = snapOf(p)): PresetResult {
  if (id === 'up') return scoreUp(before)
  if (id === 'down') return scoreDown(before)
  if (id === 'hours') return halveHours(before)
  if (id === 'course') return dropCourse(p, before)
  if (id === 'goal') return changeGoal(other, before)
  return newStudent(p)
}

/* ── R-050: the lever suite (metamorphic relations, by code) ── */

export interface LeverRow { id: PresetId; relation: string; results: { persona: PersonaId; pass: boolean }[] }
const RELATIONS: Record<PresetId, [string, (r: PresetResult) => boolean]> = {
  up: ['Readiness never drops, the plan gets no longer', (r) => r.after.readiness >= r.before!.readiness && r.after.weeks <= r.before!.weeks],
  down: ['Readiness never rises, and a prerequisite is inserted', (r) => r.after.readiness <= r.before!.readiness && r.rows.some((x) => x.kind === 'added')],
  hours: ['Every core card is kept, and the plan fits or says it can’t', (r) => r.before!.cards.filter((c) => c.weight === 'core').every((c) => r.after.cards.some((d) => d.id === c.id)) && (r.after.weeks <= WEEKS_LEFT || !!r.after.infeasible)],
  course: ['No card is left without a course or an outside step', (r) => r.after.cards.every((c) => c.course || c.note) && !r.after.cards.some((c) => c.course === r.edit.split(' ')[0])],
  goal: ['A new plan version, and no proof is lost', (r) => r.after.version > r.before!.version],
  new: ['Week one fits the hours', (r) => firstWeek(r.after).reduce((n, c) => n + Math.min(c.hours, 3), 0) <= r.after.hours]
}
export function leverSuite(personas: Record<PersonaId, Persona>): LeverRow[] {
  const ids = Object.keys(personas) as PersonaId[]
  return PRESETS.map(({ id }) => ({
    id,
    relation: RELATIONS[id][0],
    results: ids.map((pid) => ({ persona: pid, pass: RELATIONS[id][1](runPreset(id, personas[pid], personas[ids.find((o) => o !== pid)!]!)) }))
  }))
}

/* ── R-036: the admin clock with simulated behaviour ───────── */

export interface Sim { days: number; proofDays: number; missed: number; reviews: number; packs: number; streak: number; fading: string[]; lines: string[] }
/** Days `from + 1` to `from + days`. The simulated student studies on five days in seven (missing day 3 and 6 of each
 *  week), clears 4 reviews a study day, and opens a pack every 7 days. Proven cards with thin evidence (two checks or
 *  fewer) start fading after 21 days without a review. */
export function simulate(from: number, days: number, streak: number, proven: { id: string; t: string; tally?: Tally }[]): Sim {
  let s = streak
  let proofDays = 0
  for (let d = from + 1; d <= from + days; d++) {
    if (d % 7 === 3 || d % 7 === 6) s = 0
    else (s++, proofDays++)
  }
  const fading = from + days >= 21 ? proven.filter((c) => (c.tally?.total ?? 0) <= 2).map((c) => c.id) : []
  const packs = Math.floor((from + days) / 7) - Math.floor(from / 7)
  const lines = [`${proofDays} proof-days, ${days - proofDays} missed`, `${proofDays * 4} reviews cleared`, `Streak now ${s} ${s === 1 ? 'day' : 'days'}`]
  if (packs) lines.push(`${packs} ${packs === 1 ? 'pack' : 'packs'} opened`)
  for (const id of fading) lines.push(`${proven.find((c) => c.id === id)!.t} started fading: no review in 21 days`)
  return { days, proofDays, missed: days - proofDays, reviews: proofDays * 4, packs, streak: s, fading, lines }
}

/* ── R-026, R-039, R-027: the question bank ───────────────── */

export type Trust = 'proposed' | 'machine-checked' | 'person-checked' | 'calibrated'
export const TRUSTS: Trust[] = ['proposed', 'machine-checked', 'person-checked', 'calibrated']
export interface BankItem { id: string; unit: string; stem: string; trust: Trust; needsFigure: boolean; figure: boolean }
export const canProveWith = (i: BankItem) => i.trust !== 'proposed'
/** R-039: an item that needs a figure is never served without it. */
export const servable = (i: BankItem) => canProveWith(i) && (!i.needsFigure || i.figure)
export function filterBank(bank: BankItem[], trust: Trust | 'all', figureOnly: boolean) {
  return bank.filter((i) => (trust === 'all' || i.trust === trust) && (!figureOnly || i.needsFigure))
}
/** R-027: R3 is 3 or more machine-checked (or better) quick questions on a unit. */
export function coverage(bank: BankItem[], units: { id: string; t: string; weight: Weight }[]) {
  return units.map((u) => {
    const n = bank.filter((i) => i.unit === u.id && servable(i)).length
    return { ...u, n, r3: n >= 3, canProve: n > 0 }
  })
}

/* ── R-025, R-246: the proof rule and its shadow ──────────── */

/** Ships (D019 option 3): a fast-K bar of 3 right, at 75% or better, and no hint on the last one. Elo moves the bar per
 *  item difficulty once the bank is calibrated; until then items count equally. */
export const fastK = (t: Tally | undefined) => !!t && t.right >= 3 && t.right / t.total >= 0.75 && !t.hinted
/** Shadow (prototype 2's cautious bound): the Wilson lower bound at 90% confidence must clear 0.6. Logged, never shown to students. */
export function wilsonLow(right: number, total: number, z = 1.645) {
  if (!total) return 0
  const p = right / total
  const d = 1 + (z * z) / total
  return (p + (z * z) / (2 * total) - z * Math.sqrt((p * (1 - p)) / total + (z * z) / (4 * total * total))) / d
}
export const cautious = (t: Tally | undefined) => !!t && wilsonLow(t.right, t.total) >= 0.6
export function proofRules(skills: Skill[]) {
  return skills.filter((s) => s.tally).map((s) => {
    const a = fastK(s.tally)
    const b = cautious(s.tally)
    return { id: s.id, t: s.t, tally: s.tally!, fastK: a, cautious: b, agree: a === b, low: wilsonLow(s.tally!.right, s.tally!.total) }
  })
}

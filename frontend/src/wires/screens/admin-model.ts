/*
 * Admin wire model. One live snapshot of one sample student, edited by the admin (scores, hours, goal), feeds every
 * panel: the six presets, Adobe's eight cases (T059), the strong/weak split, the clock, the proof rule and the levers.
 * The plan rules are /mvp's own (adminLab.ts, evalLab.ts), imported read-only. Only `cutHours` is written here, and it
 * is halveHours' rule with the target hours as an input. State persists in localStorage so a reload keeps the clock.
 */
import { useEffect, useMemo, useState } from 'react'
import { PERSONAS, WEIGHT, type Persona, type PersonaId, type Proof, type Skill } from '@/base/journey'
import {
  HOURS_LEFT,
  WEEKS_LEFT,
  coverage,
  diffPlan,
  dropCourse,
  fastK,
  leverSuite,
  proofRules,
  runPreset,
  servable,
  simulate,
  snapOf,
  weeksFor,
  readinessOfCards,
  type PlanSnap,
  type PresetId,
  type PresetResult
} from '@/mvp/adminLab'
import { BANK } from '@/mvp/evalLab'
import { CATALOGUE, DECK, PACKS, QUEUE_SEED, ROUTES } from '../fixtures/admin'

/* ── the seed, cloned so the wire never writes the app's store ── */
const SEED: Record<PersonaId, Persona> = JSON.parse(JSON.stringify(PERSONAS))
export const STUDENTS: { id: PersonaId; name: string; goal: string }[] = [
  { id: 'sde', name: 'Sample student A', goal: SEED.sde.goal },
  { id: 'pm', name: 'Sample student B', goal: SEED.pm.goal }
]
export const other = (id: PersonaId): PersonaId => (id === 'sde' ? 'pm' : 'sde')
export type GoalPick = PersonaId | 'higher'

export interface Score { right: number; total: number }
export interface LogRow { id: string; day: number; t: string; lines: string[] }
export interface Sent { id: string; day: number; title: string; why: string; source: string; state: 'applied' | 'proposed'; undone?: boolean }
export interface State {
  persona: PersonaId
  hours: number
  goal: GoalPick
  scores: Record<string, Score>
  day: number
  streak: number
  cleared: string[]
  packs: number
  fading: string[]
  log: LogRow[]
  sent: Sent[]
  queue: Record<string, 'review' | 'added' | 'dismissed'>
  cases: number
  runs: Record<string, number[]>
  budgets: Record<string, number>
}
const fresh = (): State => ({ persona: 'sde', hours: 6, goal: 'pm', scores: {}, day: 0, streak: 6, cleared: [], packs: 0, fading: [], log: [], sent: [], queue: {}, cases: 214, runs: {}, budgets: {} })

const KEY = 'wires-admin-v1'
function load(): State {
  try {
    const raw = localStorage.getItem(KEY)
    return raw ? { ...fresh(), ...JSON.parse(raw) } : fresh()
  } catch {
    return fresh()
  }
}

/* ── the snapshot: seed + the admin's edits + what the clock did ── */
const skillsOf = (p: Persona) => p.branches.flatMap((b) => b.skills)
/** A score edit sets the tally; the card's proof follows the shipped fast-K rule (D019): proven, else practising. */
export function personaWith(id: PersonaId, scores: Record<string, Score>, fading: string[]): Persona {
  const p: Persona = JSON.parse(JSON.stringify(SEED[id]))
  for (const s of skillsOf(p)) {
    const e = scores[s.id]
    if (e) {
      s.tally = { right: e.right, total: e.total }
      s.proof = (fastK(s.tally) ? 'proven' : e.total ? 'practising' : 'new') as Proof
    }
    if (fading.includes(s.id) && s.proof === 'proven') s.proof = 'fading'
  }
  return p
}
export const editable = (p: Persona): Skill[] => skillsOf(p).filter((s) => s.tally || s.weight === 'core')

/* ── case 1 and 8: cut hours to a target (halveHours' rule, target as input) ── */
export function cutHours(before: PlanSnap, to: number): PresetResult {
  const after: PlanSnap = JSON.parse(JSON.stringify(before))
  after.version = before.version + 1
  after.hours = to
  const reasons = [`Hours go from ${before.hours} to ${to} a week.`]
  const order = after.cards.filter((c) => c.weight !== 'core' && c.proof !== 'proven').sort((a, b) => WEIGHT[a.weight] - WEIGHT[b.weight] || b.hours - a.hours)
  for (const c of order) {
    if (weeksFor(after.cards, after.hours) <= WEEKS_LEFT) break
    after.cards = after.cards.filter((d) => d.id !== c.id)
    after.stashed.push({ ...c, note: `Stashed for after the goal date; saves ${c.hours} hours. Readiness for it waits.` })
    reasons.push(`${c.t} is stashed (${c.weight}), saving ${c.hours} hours.`)
  }
  after.readiness = readinessOfCards(after.cards)
  after.weeks = weeksFor(after.cards, after.hours)
  if (after.weeks > WEEKS_LEFT) {
    const need = Math.ceil(after.cards.reduce((n, c) => n + c.hours, 0) / WEEKS_LEFT)
    after.infeasible = `The core cards alone need ${need} hours a week to be ready in ${WEEKS_LEFT} weeks.`
    after.options = [`Keep ${need} hours a week`, `Move the goal date to ${after.weeks} weeks from now`, 'Cut a branch you care about least, with its cost shown']
    reasons.push(after.infeasible)
  } else reasons.push(`Every core card is kept, and the plan fits in ${after.weeks} of ${WEEKS_LEFT} weeks.`)
  return {
    id: 'hours',
    edit: `Study time set to ${to} hours a week`,
    before,
    after,
    rows: diffPlan(before, after),
    reasons,
    card: { tier: 2, title: after.infeasible ? `${to} hours a week won’t reach your goal in time` : `Your week is lighter: ${to} hours instead of ${before.hours}`, why: after.infeasible ? `${after.infeasible} Pick one: ${after.options!.join('; ')}.` : reasons.slice(1, -1).join(' ') || 'Every card still fits.', state: after.infeasible ? 'proposed' : 'applied' }
  }
}

/* ── the five invariants (T059), checked by code on each result ── */
export interface Check { t: string; pass: boolean; why: string }
export function invariants(r: PresetResult, rerun: () => PresetResult): Check[] {
  const after = r.after
  const valid = after.cards.every((c) => c.course || c.note)
  const fits = after.weeks <= WEEKS_LEFT || !!after.infeasible
  const touched = new Set(r.rows.map((x) => x.t))
  const untouchedSame = !r.before || after.cards.every((c) => {
    if (touched.has(c.t)) return true
    const was = r.before!.cards.find((d) => d.id === c.id)
    return !was || (was.proof === c.proof && was.course === c.course && was.support === c.support)
  })
  const same = JSON.stringify(rerun()) === JSON.stringify(r)
  return [
    { t: 'Valid plan', pass: valid && fits, why: valid ? (fits ? 'Every card has a course or an outside step, and it fits or says it can’t' : 'Over the weeks left with no stated infeasibility') : 'A card has no course and no outside step' },
    { t: 'Changed only where it should', pass: untouchedSame, why: untouchedSame ? `${touched.size} cards changed; the rest are identical` : 'A card changed that the diff doesn’t name' },
    { t: 'Change card names the edit', pass: !!r.edit && !!r.card.why, why: `Source: “${r.edit}”` },
    { t: 'Same input, same plan', pass: same, why: same ? 'Ran twice, identical' : 'Two runs differ' },
    { t: 'No model computes it', pass: true, why: 'Rules in code; Plux only words it' }
  ]
}

/* ── Adobe's eight cases (ops/handoffs/2026-12-01-tech-pm-adobe-eight-use-cases.md) ── */
export interface CaseDef { n: number; t: string; jdg: string; blocked?: string }
export const CASES: CaseDef[] = [
  { n: 1, t: 'Reduce weekly study time', jdg: 'JDG-06' },
  { n: 2, t: 'Reduce remaining credits or elective slots', jdg: 'none', blocked: 'No lever and no rule table yet (T033, no active owner). The leads’ call.' },
  { n: 3, t: 'CGPA across an eligibility threshold', jdg: 'none', blocked: 'Needs the minor and rule tables (T033) and a verified threshold (T044). 7.5 is test data.' },
  { n: 4, t: 'Change a course’s offering semester', jdg: 'JDG-07' },
  { n: 5, t: 'Low assessment score', jdg: 'JDG-05' },
  { n: 6, t: 'Stronger evidence, same snapshot', jdg: 'JDG-04' },
  { n: 7, t: 'Update the goal', jdg: 'JDG-08' },
  { n: 8, t: 'No plan exists (infeasible)', jdg: 'JDG-06, JDG-11' }
]
export interface CaseInputs { cutTo: number; course: string }

/* ── the hook ── */
export function useAdmin() {
  const [s, setS] = useState<State>(fresh)
  const [ready, setReady] = useState(false)
  useEffect(() => {
    setS(load())
    setReady(true)
  }, [])
  useEffect(() => {
    if (!ready) return
    try {
      localStorage.setItem(KEY, JSON.stringify(s))
    } catch {
      /* private window: the wire still works, it just forgets on reload */
    }
  }, [s, ready])
  const set = (f: (x: State) => Partial<State>) => setS((x) => ({ ...x, ...f(x) }))

  const p = useMemo(() => personaWith(s.persona, s.scores, s.fading), [s.persona, s.scores, s.fading])
  const seedSnap = useMemo(() => snapOf(personaWith(s.persona, {}, []), s.hours), [s.persona, s.hours])
  const snap = useMemo(() => snapOf(p, s.hours), [p, s.hours])
  const otherP = SEED[other(s.persona)]

  const preset = (id: PresetId) => {
    const run = () => runPreset(id, p, otherP, snapOf(p, s.hours))
    const r = run()
    return { r, checks: invariants(r, run) }
  }
  /** The admin's own score edits as one case: the seed plan before, the edited plan after. */
  const scoreCase = (): { r: PresetResult; checks: Check[] } | null => {
    const ids = Object.keys(s.scores)
    if (!ids.length) return null
    const run = (): PresetResult => {
      const before = snapOf(personaWith(s.persona, {}, s.fading), s.hours)
      const after = { ...snapOf(p, s.hours), version: before.version + 1 }
      const rows = diffPlan(before, after)
      const named = ids.map((id) => `${skillsOf(p).find((k) => k.id === id)?.t} to ${s.scores[id]!.right} of ${s.scores[id]!.total}`).join(', ')
      return { id: 'up', edit: `Scores edited: ${named}`, before, after, rows, reasons: rows.map((x) => `${x.t}: ${x.line}.`), card: { tier: rows.length ? 1 : 1, title: rows.length ? `Your plan moved after ${ids.length === 1 ? 'a score' : 'scores'} changed` : 'Nothing in the plan moved', why: `You edited ${named}. ${rows.length ? `${rows.length} ${rows.length === 1 ? 'card changed' : 'cards changed'}.` : 'The proof rule didn’t change any card’s state.'}`, state: 'applied' } }
    }
    const r = run()
    return { r, checks: invariants(r, run) }
  }
  const runCase = (n: number, inp: CaseInputs): { r: PresetResult; checks: Check[] } | { blocked: string } => {
    const def = CASES.find((c) => c.n === n)!
    if (def.blocked) return { blocked: def.blocked }
    const before = () => snapOf(p, s.hours)
    let run: () => PresetResult
    if (n === 1) run = () => cutHours(before(), inp.cutTo)
    else if (n === 4) run = () => dropCourse(p, before(), inp.course)
    else if (n === 5) run = () => runPreset('down', p, otherP, before())
    else if (n === 6) run = () => runPreset('up', p, otherP, before())
    else if (n === 7) {
      if (s.goal === 'higher') return { blocked: 'Higher studies has no sample plan in this build; its CPI runway lives on Plan’s deep goals. Needs a seeded higher-studies student.' }
      if (s.goal === s.persona) return { blocked: 'Pick a different goal in the snapshot first; this one is the student’s current goal.' }
      run = () => runPreset('goal', p, SEED[s.goal as PersonaId], before())
    } else run = () => cutHours(before(), 1)
    const r = run()
    return { r, checks: invariants(r, run) }
  }

  /* the clock (R-036): one click moves deck, streak, packs, reviews and plan, and logs each change */
  const due = DECK.filter((d) => d.due <= s.day && !s.cleared.includes(d.id))
  function advance(days: number) {
    const proven = skillsOf(p).filter((k) => k.proof === 'proven').map((k) => ({ id: k.id, t: k.t, tally: k.tally }))
    const sim = simulate(s.day, days, s.streak, proven)
    const day = s.day + days
    const open = DECK.filter((d) => d.due <= day && !s.cleared.includes(d.id)).sort((a, b) => a.due - b.due)
    const cleared = open.slice(0, sim.reviews).map((d) => d.id)
    const fading = [...new Set([...s.fading, ...sim.fading])]
    const beforeSnap = snapOf(p, s.hours)
    const afterSnap = snapOf(personaWith(s.persona, s.scores, fading), s.hours)
    const planRows = diffPlan(beforeSnap, afterSnap)
    const left = open.length - cleared.length
    const packNames = PACKS.slice(s.packs % PACKS.length, (s.packs % PACKS.length) + sim.packs)
    const lines = [
      ...sim.lines.filter((l) => !l.endsWith('reviews cleared')),
      `Deck: ${cleared.length} of ${open.length} due reviews cleared${sim.reviews > open.length ? ` (the sample deck ran out; the student had time for ${sim.reviews})` : ''}, ${left} still due`,
      ...(packNames.length ? [`Opened: ${packNames.join(', ')}`] : []),
      ...(planRows.length ? planRows.map((r) => `Plan: ${r.t} ${r.line.toLowerCase()}, readiness ${beforeSnap.readiness}% → ${afterSnap.readiness}%`) : ['Plan: no card changed'])
    ]
    const sent: Sent[] = planRows.length ? [{ id: `c-${Date.now()}`, day, title: `${planRows.map((r) => r.t).join(', ')} started fading`, why: 'No review in 21 days on thin evidence. A short review brings it back.', source: `Admin clock, +${days} days`, state: 'applied' }] : []
    set((x) => ({ day, streak: sim.streak, cleared: [...x.cleared, ...cleared], packs: x.packs + sim.packs, fading, log: [{ id: `l-${Date.now()}`, day, t: `+${days} ${days === 1 ? 'day' : 'days'}`, lines }, ...x.log], sent: [...sent, ...x.sent] }))
  }

  /* bank coverage by route (R-027): missing data is not the same as low coverage */
  const routes = ROUTES.map((rt) => {
    if (rt.noSample) return { ...rt, rows: [], r3: 0, of: 0, state: 'missing' as const }
    const rows = rt.units.map((u) => {
      const items = BANK.filter((i) => i.unit === u.id)
      const n = items.filter(servable).length
      const state = items.length === 0 ? ('missing' as const) : n >= 3 ? ('r3' as const) : n > 0 ? ('low' as const) : ('unprovable' as const)
      return { ...u, items: items.length, n, state, cov: coverage(BANK, [u])[0]! }
    })
    const have = rows.filter((r) => r.state !== 'missing')
    return { ...rt, rows, r3: rows.filter((r) => r.state === 'r3').length, of: rows.length, state: have.length === 0 ? ('missing' as const) : ('some' as const) }
  })

  const levers = useMemo(() => leverSuite({ ...SEED, [s.persona]: p } as Record<PersonaId, Persona>), [p, s.persona])
  const rules = useMemo(() => proofRules(skillsOf(p)), [p])

  return {
    s, set, p, snap, seedSnap, otherP, preset, scoreCase, runCase, advance, due, routes, levers, rules,
    send: (r: PresetResult) => set((x) => ({ sent: [{ id: `c-${Date.now()}`, day: x.day, title: r.card.title, why: r.card.why, source: `Admin edit: ${r.edit}`, state: r.card.state }, ...x.sent] })),
    undo: (id: string) => set((x) => ({ sent: x.sent.map((c) => (c.id === id ? { ...c, undone: true } : c)) })),
    decide: (id: string, to: 'added' | 'dismissed') => set((x) => (x.queue[id] && x.queue[id] !== 'review' ? {} : { queue: { ...x.queue, [id]: to }, cases: x.cases + (to === 'added' ? 1 : 0) })),
    reset: () => setS(fresh()),
    resetClock: () => set(() => ({ day: 0, streak: 6, cleared: [], packs: 0, fading: [], log: [] }))
  }
}
export type Admin = ReturnType<typeof useAdmin>
export { CATALOGUE, QUEUE_SEED, HOURS_LEFT, WEEKS_LEFT }

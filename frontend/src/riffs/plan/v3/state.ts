/**
 * Plan riff v3: one small valtio store. Every move the student makes can be taken back, and every rule is a pure
 * function of the store (state.test.ts).
 */
import { proxy } from 'valtio/vanilla'
import { runway, TERMS_LEFT } from '@/mvp/planRules'
import { cardOf, detailOf, openSkillCard, proofOf } from '@/base/cards'
import { findSkill } from '@/base/journey'
import { strictLive } from '@/api/client'
import type { LivePlan } from './api'
import { liveDays, liveVersions, type LiveVersion } from './live'
import { DAYS, EXAM_DAYS, FACE, GOALS, RECORD, SKIPS, stop, VERSIONS, type Dist, type Scenario, type Version } from './data'

export type Sheet =
  | { k: 'card'; id: string } | { k: 'course'; code: string } | { k: 'day'; i: number } | { k: 'goals' } | { k: 'probe' }
  | { k: 'exams'; paper?: string } | { k: 'cards' } | { k: 'history'; v?: number } | { k: 'runway' } | { k: 'terms'; term?: string }
  | { k: 'electives' } | { k: 'registration' } | { k: 'deep'; id?: string } | { k: 'added' } | { k: 'row'; id: string }
  | null

export const plan = proxy({
  scenario: 'normal' as Scenario,
  dist: 'today' as Dist,
  /** which way the last step went, for the entrance */
  came: 'next' as 'next' | 'prev',
  /** the last step came by the pull card: its curtain is the entrance, so the page has none of its own */
  pulled: false,
  mins: 10 as 5 | 10 | 30,
  sheet: null as Sheet,
  /** the student's own moves */
  added: [] as string[],
  letter: null as string | null,
  lead: 'sde',
  clashMoved: false,
  proposal: 'proposed' as 'proposed' | 'accepted' | 'declined',
  putBack: [] as number[],
  objected: {} as Record<number, string>,
  cgpa: RECORD.cpi as number | null,
  target: RECORD.target,
  /** the target is our guess (CGPA + 0.5) until the student sets one on the runway */
  targetEstimated: false,
  electivePick: null as string | null,
  examDate: null as string | null,
  probe: {} as Record<string, { pred?: number; ans?: number }>,
  switching: null as string | null,
  live: null as LivePlan | null,
  /** the first load has answered or failed; until then nothing sample shows (audit fix, 6 Dec) */
  settled: false,
})

export const act = {
  scenario(s: Scenario) {
    plan.scenario = s
    plan.cgpa = s === 'nocgpa' ? null : RECORD.cpi
  },
  go(d: Dist, came: 'next' | 'prev' = 'next', pulled = false) {
    plan.came = came
    plan.pulled = pulled
    plan.dist = d
    plan.sheet = null
  },
  /* a card is picked up and shown at its full size over the page (the lead, 6 Dec), not opened in a sheet */
  open(s: Sheet) {
    if (s?.k === 'card') {
      const st = stop(s.id)
      const skill = findSkill(s.id)
      if (st && skill) {
        const proof = FACE[st.state]
        return openSkillCard(cardOf(skill), proofOf({ proof, advanced: skill.advanced }), detailOf({ ...skill, proof }))
      }
    }
    plan.sheet = s
  },
  close() { plan.sheet = null },
  addBack(id: string) { if (!plan.added.includes(id)) plan.added.push(id) },
  undoAddBack(id: string) { plan.added = plan.added.filter((x) => x !== id) },
  lead(id: string) { plan.lead = id; plan.switching = null },
}

/** The planner answered for the week: the screen then shows its days, an empty day stays free, and the demo days (dev bar) are off. */
export const liveWeek = (s: { live: LivePlan | null }) => (s.live?.days.live ? s.live : null)

/** The sample only shows once the first load has settled with no live answer at all (the backend away, and not strict
 *  live mode). While loading, or when any part answered, a part with no answer shows as not loaded, never as sample. */
export const sampleView = (s: { settled: boolean; live: LivePlan | null } = plan) => s.settled && !s.live?.live && !strictLive()

export const days = (s = plan) => {
  const lw = liveWeek(s)
  if (lw) return liveDays(lw.days)
  if (!sampleView(s)) return []
  const base = s.scenario === 'exam' ? EXAM_DAYS : DAYS
  return base.map((d) => {
    let sessions = d.sessions
    if (d.clash && s.clashMoved) sessions = []
    if (d.d === 'Sun' && s.clashMoved) sessions = [...sessions, { ...DAYS[1]!.sessions[0]!, id: 's1-moved', at: '11 am' }]
    if (d.d === 'Thu') sessions = [...sessions, ...s.added.map((id) => { const x = SKIPS.find((k) => k.id === id)!; return { id: `add-${id}`, t: x.t, course: 'Goal', m: x.mins, kind: 'new' as const, at: '9 pm', added: true } })]
    if (d.d === 'Thu' && s.proposal === 'accepted') sessions = [...sessions, { id: 'timed', t: 'Timed sets', course: 'Goal', m: 20, kind: 'practice' as const, at: '7 pm' }]
    return { ...d, sessions, clash: s.clashMoved ? undefined : d.clash }
  })
}
export const weekMinutes = (s = plan) => days(s).reduce((a, d) => a + d.sessions.reduce((b, x) => b + x.m, 0), 0)
export const fmtMin = (m: number) => (m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60}` : ''}`)

/** the student's own moves become plan versions after the fixture history */
export function versions(s = plan): (Version | LiveVersion)[] {
  if (s.live?.log.live) return liveVersions(s.live.log.entries as never)
  const out = VERSIONS.map((v) => (v.tier === 'proposed' ? { ...v, tier: s.proposal === 'accepted' ? ('applied' as const) : v.tier } : v)).filter((v) => !(v.tier === 'proposed' && s.proposal === 'declined'))
  let n = VERSIONS.length + 1
  for (const id of s.added) {
    const x = SKIPS.find((k) => k.id === id)!
    out.push({ v: n++, when: 'Just now', why: `You added ${x.t} back`, by: 'You', source: 'You, on the trail’s end', tier: 'applied', moved: [{ t: x.t, kind: 'added', to: `Thu, ${x.mins} min` }], slipped: [] })
  }
  if (s.clashMoved) out.push({ v: n++, when: 'Just now', why: 'Search trees moved off the mock round', by: 'You', source: 'Your calendar', tier: 'applied', moved: [{ t: 'Search trees', kind: 'moved', from: 'Sat 6 pm', to: 'Sun 11 am' }], slipped: [] })
  if (s.lead !== 'sde') out.push({ v: n++, when: 'Just now', why: `You made ${GOALS.find((g) => g.id === s.lead)!.t} your lead goal`, by: 'You', source: 'You, on Goals', tier: 'applied', moved: [], slipped: [] })
  return out
}

/** OUT-14: the SPI each remaining term needs; null CGPA means the plan asks for it (T132) */
export function runwayOf(s = plan) {
  if (s.cgpa == null) return null
  const d = s.live?.degree
  if (d?.live) return runway(s.cgpa, d.credits_done ?? 0, s.target, d.terms!.filter((t) => t.state !== 'done').map((t) => ({ n: t.n, credits: t.credits })))
  return runway(s.cgpa, RECORD.done, s.target, TERMS_LEFT)
}

/** The planner answered: keep its answers, and take the student's own CPI from the record (unknown stays unknown, so the plan asks). */
export function applyLive(live: LivePlan) {
  plan.live = live
  if (live.degree.live) {
    plan.cgpa = live.degree.cpi ?? null
    if (live.degree.target?.cpi != null) {
      plan.target = live.degree.target.cpi
      plan.targetEstimated = false
    } else if (plan.cgpa != null && (plan.targetEstimated || plan.target === RECORD.target)) {
      // no live target: a guess a half point up, capped at 10, unless the student already set their own
      plan.target = Math.min(10, Math.round((plan.cgpa + 0.5) * 10) / 10)
      plan.targetEstimated = true
    }
  }
}

/** Buttons on sample content (the demo trail, cards and courses) do nothing real. They are disabled, with the reason, unless the sample view is what's showing (so also while the first load is out). */
export const sampleOnly = () => !sampleView()
export const SAMPLE_WHY = 'Sample content: this isn’t part of your plan yet'

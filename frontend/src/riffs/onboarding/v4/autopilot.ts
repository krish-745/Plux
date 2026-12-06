/**
 * Decision 6: onboarding autopilot. One of the demo students' own profile (their GET /api/students row) is turned into
 * the answers each onboarding step takes, so the flow can be shown filled in step by step. Flow plays them through the
 * real cards and never starts a draft or finishes one, so no new student is made; at the end the app opens as that
 * student. The quick check takes the skip answer. The teach step picks a course the student has done, and the
 * test-out on it is live: Prove it is pressed for them, and whoever is presenting answers the three questions.
 * The test-out runs on its own onboarding draft (pilotDraft), which is never finished, so those answers stay on the
 * draft and never reach the student's record or scores. The replay asks each student the same questions every time.
 */
import { get } from '@/api/client'
import { saveStep, startDraft } from './api'
import { DEMO_STUDENTS } from '@/api/demoStudents'
import { goal, LEARN_BY, NOT_SURE, parseProgramme, programme, VOICES } from './script'
import { t } from './copy'

export type Logged = { v: unknown; said?: string }
export interface PilotRow { id: string; programme?: string | null; semester?: number | null; cgpa?: number | null; goal_id?: string | null; goal?: string | null; weekly_hours?: number | null; preferences?: string[] | null }

/** The hero chip that starts it, and the student a chip's words name (null when they aren't a chip). */
export const pilotChip = (sid: string) => `Replay ${sid}’s answers`
export function pilotOf(text: string): string | null {
  const m = text.match(/^Replay (\w+)’s answers$/)
  return m && (DEMO_STUDENTS as readonly string[]).includes(m[1]!) ? m[1]! : null
}

const SESSION = 25

/** The course each walk-through student offers to teach a junior: one they've done, that points at their goal
 *  (names as GET /teachable gives them, for their own programme). */
export const PROVE: Record<string, string> = {
  N01: 'Calculus and Linear Algebra',
  C011: 'Probability and Stochastic Processes',
  S037: 'Data Structure'
}

/** A draft for the replay's test-out only: their programme and semester, so the offered courses are theirs.
 *  It is never finished. */
export async function pilotDraft(row: PilotRow): Promise<string> {
  const d = await startDraft()
  if (row.programme) await saveStep(d.id, 'background', { programme: row.programme, semester: Math.min(8, Math.max(1, Math.round(row.semester ?? 1))) })
  return d.id
}

/** Every step's answer, keyed by the step's name in Flow, from the student's row. */
export function pilotAnswers(row: PilotRow): Record<string, Logged> {
  const lead = row.goal_id || NOT_SURE
  const leadName = goal(lead)?.name ?? row.goal ?? t('goalNotSure')
  const prog = parseProgramme(row.programme ?? '') ?? 'other'
  const sem = Math.min(8, Math.max(1, Math.round(row.semester ?? 1)))
  const hours = Math.max(1, Math.round(row.weekly_hours ?? 6))
  const learnBy = (row.preferences ?? []).filter((p) => LEARN_BY.some((l) => l.id === p))
  const cgpa = typeof row.cgpa === 'number' && row.cgpa > 0 && row.cgpa <= 10 ? row.cgpa : null
  return {
    who: { v: row.id, said: row.id },
    consent: { v: undefined, said: t('consentGo') },
    teach: PROVE[row.id] ? { v: PROVE[row.id], said: PROVE[row.id] } : { v: null, said: t('teachNone') },
    teachOffer: { v: true, said: t('teachGo') },
    goals: { v: [lead, []], said: leadName },
    // only asked when the goal isn't one Funda can plan; the first plannable goal stands in
    sharpen: { v: goal(lead)?.mapped ? lead : 'GOAL_SDE', said: goal(goal(lead)?.mapped ? lead : 'GOAL_SDE')?.name },
    background: { v: [prog, sem], said: `${programme(prog)?.short}, semester ${sem}` },
    cores: { v: [], said: t('coresGo') },
    grades: { v: [cgpa == null ? 'skip' : 'type', undefined], said: cgpa == null ? t('gradesSkip') : t('gradesType') },
    cgpa: { v: cgpa ?? 'unknown', said: cgpa == null ? 'Not sure' : String(cgpa) },
    rapid: { v: false, said: t('checkSkip') },
    time: { v: [hours, SESSION, learnBy], said: `${hours} hours a week, ${SESSION} minutes at a time` },
    voice: { v: VOICES[0]!.id, said: t('voiceGo') },
    about: { v: '', said: t('aboutSkip') },
    finish: { v: undefined, said: t('finishGo') }
  }
}

/** The demo student's row, or null when the backend doesn't have it. */
export const pilotRow = (sid: string) => get<PilotRow[]>('/api/students').then((l) => l.find((x) => x.id === sid) ?? null, () => null)

/**
 * The top bar's counts, for the student signed in: the next exam (GET /api/calendar/student/{sid}), the weekly streak
 * and the points to spend (GET /api/students/{sid}/rewards, prototype/api/rewards.py compute()). Nothing here is a
 * sample: until the server answers, and when it can't, the bar shows no counts at all rather than someone else's
 * (lead, 6 Dec: "they are hardcoded... make it different for every student").
 */
import { proxy } from 'valtio/vanilla'
import { get, sid } from '@/api/client'

export type TopExam = { course: string; when: string; inDays: number }
export type TopCounts = {
  status: 'idle' | 'loading' | 'live' | 'down'
  /** whose counts these are; a change of student reloads them */
  of: string
  /** weeks in a row with the week's proof days met (rewards.py week_streak) */
  weeks: number
  thisWeek: { done: number; target: number }
  /** points left to spend (rewards.py wallet) */
  wallet: number
  exam: TopExam | null
  /** which of the two answered; a count shows only when its own source did */
  has: { rewards: boolean; calendar: boolean }
}

export const top = proxy<TopCounts>({ status: 'idle', of: '', weeks: 0, thisWeek: { done: 0, target: 0 }, wallet: 0, exam: null, has: { rewards: false, calendar: false } })

type RawRewards = { wallet?: number; streak?: { streak?: number; this_week?: { proof_days?: number; target?: number } } }
type RawCalendar = { today?: string; exams?: { exam_date: string; course_id: string }[] }

const SHORT = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const noon = (iso: string) => new Date(`${iso}T12:00:00`)

/** The next exam on or after the calendar's today, or null. */
export function nextExamOf(cal: RawCalendar | undefined): TopExam | null {
  if (!cal?.today) return null
  const t0 = noon(cal.today).getTime()
  const all = (cal.exams ?? [])
    .map((e) => {
      const d = noon(e.exam_date)
      return { course: e.course_id, when: `${SHORT[(d.getDay() + 6) % 7]} ${d.getDate()} ${MONTHS[d.getMonth()]}`, inDays: Math.round((d.getTime() - t0) / 86400000) }
    })
    .filter((e) => e.inDays >= 0)
    .sort((a, b) => a.inDays - b.inDays)
  return all[0] ?? null
}

let inflight: Promise<void> | null = null

/** Load (or refresh) the counts for a student. Safe to call often: one request pair at a time. */
export function loadTopCounts(student = sid()): Promise<void> {
  if (inflight) return inflight
  if (top.of !== student) Object.assign(top, { status: 'loading', of: student, weeks: 0, thisWeek: { done: 0, target: 0 }, wallet: 0, exam: null, has: { rewards: false, calendar: false } })
  const s = encodeURIComponent(student)
  inflight = Promise.allSettled([get<RawRewards>(`/api/students/${s}/rewards`), get<RawCalendar>(`/api/calendar/student/${s}`)])
    .then(([rw, cal]) => {
      if (top.of !== student) return
      if (rw.status === 'rejected' && cal.status === 'rejected') {
        if (top.status !== 'live') top.status = 'down'
        return
      }
      if (rw.status === 'fulfilled') {
        const r = rw.value ?? {}
        top.weeks = r.streak?.streak ?? 0
        top.thisWeek = { done: r.streak?.this_week?.proof_days ?? 0, target: r.streak?.this_week?.target ?? 0 }
        top.wallet = Math.max(0, r.wallet ?? 0)
        top.has.rewards = true
      }
      if (cal.status === 'fulfilled') {
        top.exam = nextExamOf(cal.value)
        top.has.calendar = true
      }
      top.status = 'live'
    })
    .finally(() => (inflight = null))
  return inflight
}

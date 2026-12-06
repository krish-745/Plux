import { get, sid } from './client'

export async function studentToday(student = sid()): Promise<string> {
  const { today } = await get<{ today: string }>(`/api/calendar/student/${encodeURIComponent(student)}`)
  return today
}

/** Use the student's calendar date with the current time of day. */
export async function studentClock(): Promise<number> {
  const today = await studentToday()
  const now = new Date()
  if (!/^\d{4}-\d{2}-\d{2}$/.test(today)) return now.getTime()
  const clock = Date.parse(today + now.toISOString().slice(10))
  return Number.isFinite(clock) ? clock : now.getTime()
}

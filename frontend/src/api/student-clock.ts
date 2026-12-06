import { get, sid } from './client'

/** Use the student's calendar date with the current time of day. */
export async function studentClock(student = sid()): Promise<number> {
  const { today } = await get<{ today: string }>(`/api/calendar/student/${encodeURIComponent(student)}`)
  const now = new Date()
  if (!/^\d{4}-\d{2}-\d{2}$/.test(today)) return now.getTime()
  const clock = Date.parse(today + now.toISOString().slice(10))
  return Number.isFinite(clock) ? clock : now.getTime()
}

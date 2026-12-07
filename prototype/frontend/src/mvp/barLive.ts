/**
 * The top bar and the changes tray, read from the live student: streak and points (GET /progress), the next dated exam
 * (GET /api/calendar/student/{sid}), and the tray's rows (GET /proposals waiting for a yes, GET /history for what the
 * plan already changed). `live` is false until the backend answers; the bar and the tray then keep their sample.
 */
import { proxy } from 'valtio/vanilla'
import { get, liveOr, post, sid } from '@/api/client'
import { liveExams, type RawCalendar } from '@/riffs/today/v2/live'
import type { TrayItem } from './tray'

type RawProposal = { id: number; kind?: string; reason?: string; payload?: Record<string, unknown>; preview?: { added?: string[]; removed?: string[]; moved?: string[] } }
type RawChange = { version: number; text?: string; why?: string; trigger_words?: string; initial?: boolean }

export const bar = proxy({
  live: false,
  /** the plan's proposals or history answered: the tray shows `items`, even when empty */
  itemsLive: false,
  streak: 0,
  points: 0,
  exam: null as { course: string; when: string; inDays: number } | null,
  items: [] as TrayItem[],
})

const list = (xs?: string[]) => (xs ?? []).slice(0, 3).join(', ')
const words = (p: RawProposal) =>
  p.preview?.added?.length ? `Add ${list(p.preview.added)}`
  : p.preview?.removed?.length ? `Drop ${list(p.preview.removed)}`
  : p.preview?.moved?.length ? `Move ${list(p.preview.moved)}`
  : (p.kind ?? 'A change to your plan').replace(/_/g, ' ')

export async function loadBar() {
  const base = `/api/students/${sid()}`
  const [progress, cal, props, hist] = await Promise.all([
    liveOr(() => get<{ points?: number; streak?: number }>(`${base}/progress`), null, 'bar progress'),
    liveOr(() => get<RawCalendar>(`/api/calendar/student/${sid()}`), null, 'bar calendar'),
    liveOr(() => get<RawProposal[]>(`${base}/proposals`), null, 'bar proposals'),
    liveOr(() => get<RawChange[]>(`${base}/history?limit=8`), null, 'bar history'),
  ])
  if (progress.live && progress.data) Object.assign(bar, { live: true, streak: progress.data.streak ?? 0, points: progress.data.points ?? 0 })
  const next = cal.live && cal.data ? liveExams(cal.data)[0] : undefined
  if (cal.live) bar.exam = next ? { course: next.course, when: next.when, inDays: next.inDays } : null
  if (props.live || hist.live) {
    const waiting = (props.data ?? []).map<TrayItem>((p) => ({ id: `live-p${p.id}`, kind: 'plan', title: words(p), why: p.reason ?? '', state: 'waiting', href: '#map' }))
    const done = (hist.data ?? []).filter((c) => !c.initial).map<TrayItem>((c) => ({ id: `live-v${c.version}`, kind: 'plan', title: c.text ?? c.trigger_words ?? `Plan version ${c.version}`, why: c.why ?? '', state: 'settled', said: 'Done by Plux', href: '#map' }))
    bar.items = [...waiting, ...done]
    bar.itemsLive = true
  }
}

/** Approve or decline a live proposal row, then read the lists again. */
export async function answerLive(it: TrayItem, yes: boolean) {
  const id = Number(it.id.slice('live-p'.length))
  if (yes) await post(`/api/students/${sid()}/proposals/${id}/approve`)
  else await post(`/api/students/${sid()}/proposals/${id}/decline`, { reason: 'something_else' })
  await loadBar()
}
export const isLive = (it: TrayItem) => it.id.startsWith('live-p')

/*
 * The student's own proof levels for the notebook's dots: one GET of /api/students/{sid}/model (each topic's state),
 * kept in a module-level map by topic id and by name (a block's skill_id may be either). The notebook only reads it (NB-06).
 */
import { get, liveOr, sid } from '@/api/client'
import type { Mastery } from '@/base/ds/Notebook'
import type { Book } from './data'

/** the engine's proof states, said the way the notebook's dots say them */
const OF: Record<string, Mastery> = { proven: 'proven', practising: 'practised', review_due: 'shaky', you_said_so: 'new', not_started: 'new' }
const live = new Map<string, Mastery>()
/** the goal's topics by name, the ones it weighs most first (/model for_goal, goal_level) */
let goalRoute: string[] = []
export const goalTopics = () => goalRoute
export const liveMastery = (id: string): Mastery | undefined => live.get(id)

/** Load once per notebook open; an unreachable server leaves the map as it was. */
export async function loadMastery(): Promise<void> {
  const r = await liveOr(() => get<{ topics?: { topic: string; name?: string; state: string; for_goal?: boolean; goal_level?: number }[] }>(`/api/students/${encodeURIComponent(sid())}/model`), { topics: [] }, 'notebook: model')
  if (!r.live) return
  live.clear()
  goalRoute = (r.data.topics ?? []).filter((t) => t.for_goal && t.name).sort((a, b) => (b.goal_level ?? 0) - (a.goal_level ?? 0)).slice(0, 8).map((t) => t.name!)
  for (const t of r.data.topics ?? []) {
    const m = OF[t.state] ?? 'new'
    live.set(t.topic, m)
    if (t.name) live.set(t.name, m)
  }
}

type Semester = { goal?: string; semesters?: { semester: number; courses: { code: string; name: string; feeds?: string[] }[] }[] }
/** The student's books: this semester's courses (code, name, the topics each feeds, in order) and their goal's route. */
export async function loadBooks(): Promise<Book[]> {
  const r = await liveOr(() => get<Semester>(`/api/students/${encodeURIComponent(sid())}/plan/semester`), {}, 'notebook: courses')
  if (!r.live) return []
  const now = r.data.semesters?.[0]?.courses ?? []
  const books: Book[] = now.map((c) => ({ id: c.code, title: c.name, kind: 'course', code: c.code.replace(/^([A-Z]+)(\d+)$/, '$1 $2'), order: c.feeds ?? [] }))
  if (r.data.goal && goalRoute.length) books.push({ id: 'goal', title: r.data.goal, kind: 'goal', code: 'Goal', order: goalRoute })
  return books
}

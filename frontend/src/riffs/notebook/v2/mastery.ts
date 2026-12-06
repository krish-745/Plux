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
/** the student's next step (GET /today), so an empty notebook points at their own next thing, not a generic line */
let step: { topic: string; name: string } | null = null
export const nextStep = () => step
export async function loadBooks(): Promise<Book[]> {
  const base = `/api/students/${encodeURIComponent(sid())}`
  const [r, t] = await Promise.all([
    liveOr(() => get<Semester>(`${base}/plan/semester`), {}, 'notebook: courses'),
    liveOr(() => get<{ step?: { topic?: string; topic_name?: string } | null }>(`${base}/today?minutes=10`), {}, 'notebook: step'),
  ])
  step = t.live && t.data.step?.topic ? { topic: t.data.step.topic, name: t.data.step.topic_name ?? t.data.step.topic } : null
  if (!r.live) return []
  const now = r.data.semesters?.[0]?.courses ?? []
  /* a course with no syllabus topics has nothing to file under; the shelf holds five courses and the goal (it is sized for six) */
  const books: Book[] = now.filter((c) => c.feeds?.length).slice(0, 5).map((c) => ({ id: c.code, title: c.name, kind: 'course', code: c.code.replace(/^([A-Z]+)(\d+)$/, '$1 $2'), order: c.feeds ?? [] }))
  if (r.data.goal && goalRoute.length) books.push({ id: 'goal', title: r.data.goal, kind: 'goal', code: 'Goal', order: goalRoute })
  return books
}

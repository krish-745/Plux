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
let goalRouteIds: string[] = []
export const goalTopics = () => goalRoute
export const liveMastery = (id: string): Mastery | undefined => live.get(id)
/* The server files a block under a topic id and a home book id (notebook_filing.home_for, 7.21); the shelf's
 * books order topics by name and call the goal 'goal'. These two read a server block into the shelf's terms. */
const names = new Map<string, string>()
let goalHome: string | null = null
export const topicName = (id: string): string => names.get(id) ?? id
export const shelfHome = (home: string | undefined): string | undefined => (home && home === goalHome ? 'goal' : home)

/** Load once per notebook open; an unreachable server leaves the map as it was. */
export async function loadMastery(): Promise<void> {
  const r = await liveOr(() => get<{ topics?: { topic: string; name?: string; state: string; for_goal?: boolean; goal_level?: number }[] }>(`/api/students/${encodeURIComponent(sid())}/model`), { topics: [] }, 'notebook: model')
  if (!r.live) return
  live.clear()
  names.clear()
  const route = (r.data.topics ?? []).filter((t) => t.for_goal && t.name).sort((a, b) => (b.goal_level ?? 0) - (a.goal_level ?? 0)).slice(0, 8)
  goalRoute = route.map((t) => t.name!)
  goalRouteIds = route.map((t) => t.topic)
  for (const t of r.data.topics ?? []) {
    const m = OF[t.state] ?? 'new'
    live.set(t.topic, m)
    if (t.name) (live.set(t.name, m), names.set(t.topic, t.name))
  }
}

const KNOWN: [RegExp, string][] = [[/Artificial Intelligence/i, 'AI'], [/Machine Learning/i, 'ML'], [/Computer Science/i, 'CS'], [/Computer Organi[sz]ation/i, 'Comp. Org.'], [/^Engineering\s+/i, 'Eng. ']]
/** A spine reads whole: a book's short name (17 characters fit). "Literature: Voices and Culture" → "Literature",
 *  "Introduction to Data Science" → "Data Science", "Engineering Materials" → "Eng. Materials". */
export function spineTitle(t: string, max = 18): string {
  let s = t.split(':')[0]!.replace(/^(Introduction to|Fundamentals of|Principles of|Basics of|Elements of)\s+/i, '').trim()
  for (const [re, w] of KNOWN) s = s.replace(re, w)
  if (s.length <= max) return s
  const head = s.split(/\s+and\s+|,/i)[0]!.trim()
  if (head.length <= max) return head
  const w = head.split(/\s+/)
  const two = w.slice(0, 2).join(' ')
  if (two.length <= max && !/^(or|of|and|the|in|to|for|on)$/i.test(w[1] ?? '')) return two
  const abbr = `${w[0]!.slice(0, w[0]!.length > 5 ? 4 : w[0]!.length)}. ${w[1] ?? ''}`.trim()
  return abbr.length <= max + 1 ? abbr : w[0]!
}
type Semester = { goal?: string; goal_id?: string; semesters?: { semester: number; courses: { code: string; name: string; feeds?: string[]; feed_ids?: string[] }[] }[] }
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
  goalHome = r.data.goal_id ?? null
  const now = r.data.semesters?.[0]?.courses ?? []
  /* a course with no syllabus topics has nothing to file under; the shelf holds five courses and the goal (it is sized for six) */
  const books: Book[] = now.filter((c) => c.feeds?.length).slice(0, 5).map((c) => ({ id: c.code, title: spineTitle(c.name), kind: 'course', code: c.code.replace(/^([A-Z]+)(\d+)$/, '$1 $2'), order: c.feeds ?? [], ids: c.feed_ids?.length === c.feeds?.length ? c.feed_ids : undefined }))
  if (r.data.goal && goalRoute.length) books.push({ id: 'goal', title: spineTitle(r.data.goal), kind: 'goal', code: 'Goal', order: goalRoute, ids: goalRouteIds })
  return books
}

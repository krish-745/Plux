/*
 * The student's own proof levels for the notebook's dots: one GET of /api/students/{sid}/model (each topic's state),
 * kept in a module-level map by topic id and by name (a block's skill_id may be either). The notebook only reads it (NB-06).
 */
import { get, liveOr, sid } from '@/api/client'
import type { Mastery } from '@/base/ds/Notebook'

/** the engine's proof states, said the way the notebook's dots say them */
const OF: Record<string, Mastery> = { proven: 'proven', practising: 'practised', review_due: 'shaky', you_said_so: 'new', not_started: 'new' }
const live = new Map<string, Mastery>()
export const liveMastery = (id: string): Mastery | undefined => live.get(id)

/** Load once per notebook open; an unreachable server leaves the map as it was. */
export async function loadMastery(): Promise<void> {
  const r = await liveOr(() => get<{ topics?: { topic: string; name?: string; state: string }[] }>(`/api/students/${encodeURIComponent(sid())}/model`), { topics: [] }, 'notebook: model')
  if (!r.live) return
  live.clear()
  for (const t of r.data.topics ?? []) {
    const m = OF[t.state] ?? 'new'
    live.set(t.topic, m)
    if (t.name) live.set(t.name, m)
  }
}

/**
 * Save to notebook, the one client every page uses (PRD v2 §3.15 NB-01, R-178). It POSTs a block to
 * /api/students/{sid}/notebook through the notebook riff's own adapters (riffs/notebook/v1/api.ts).
 * The server does not dedupe, so the same source id is looked up first (GET) and saved once: a second tap says "already".
 * Sample data never posts. Nothing here is a model call; the text saved is what the page showed.
 */
import { proxy } from 'valtio/vanilla'
import { sid } from '@/api/client'
import { listRows, saveRow, type Row, type Save } from '@/riffs/notebook/v1/api'
import { skillOf } from '@/riffs/notebook/v1/data'

export interface NbItem {
  /** What it came from (card, item, step or turn id). Saving the same source twice keeps one block. */
  source: string
  /** The skill it is filed under (NB-03); null files it Loose. */
  skill: string | null
  kind: Save['kind']
  author: Save['author']
  text: string
  /** Where it came from, in words: "Today · a check on Recursion". */
  from: string
  /** Questions: yours, right, the worked solution; a Plux answer: its citations. */
  extra?: Record<string, unknown>
}
export type SaveResult = 'saved' | 'already' | 'sample'

const key = (student: string, source: string) => `${student}|${source}`
/** Sources known to be in this student's notebook, so a button reads "Saved" without asking again. */
export const kept = proxy<{ ids: Record<string, true> }>({ ids: {} })
export const isKept = (source: string, student = sid()) => !!kept.ids[key(student, source)]
const mark = (student: string, source: string) => { kept.ids[key(student, source)] = true }

/** The POST body. The book is the skill's course when the notebook knows it, so the block is filed with its skill. */
export function payload(item: NbItem): Save {
  const home = skillOf(item.skill)?.course
  return {
    kind: item.kind,
    source_id: item.source,
    skill_id: item.skill,
    author: item.author,
    content: { kind: item.kind === 'own words' ? 'own' : item.kind, text: item.text, from: item.from, ...(home ? { home } : {}), ...item.extra },
  }
}

const loaded = new Map<string, Promise<void>>()
/** Reads the student's saved sources once, so a reload shows "Saved" on what is already there. A failed read is retried. */
export function loadKept(student = sid()): Promise<void> {
  let p = loaded.get(student)
  if (!p) {
    p = listRows(student).then((rows) => { for (const r of rows) if (r.source_id) mark(student, r.source_id) })
    p.catch(() => loaded.delete(student))
    loaded.set(student, p)
  }
  return p
}

const inflight = new Map<string, Promise<SaveResult>>()
/**
 * Awaits the server. Throws (ApiError or a network error) when the save did not reach it, so the caller keeps its
 * button enabled and shows the reason. `sample: true` posts nothing.
 */
export function saveToNotebook(item: NbItem, opts: { sample?: boolean; student?: string } = {}): Promise<SaveResult> {
  if (opts.sample) return Promise.resolve('sample')
  const student = opts.student ?? sid()
  const k = key(student, item.source)
  if (kept.ids[k]) return Promise.resolve('already')
  const running = inflight.get(k)
  if (running) return running
  const run = (async (): Promise<SaveResult> => {
    const rows: Row[] = await listRows(student)
    if (rows.some((r) => r.source_id === item.source)) { mark(student, item.source); return 'already' }
    await saveRow(payload(item), student)
    mark(student, item.source)
    return 'saved'
  })()
  inflight.set(k, run)
  const clear = () => inflight.delete(k)
  run.then(clear, clear)
  return run
}

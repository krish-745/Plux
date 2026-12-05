/**
 * Save to notebook, the one client every page uses (PRD v2 §3.15 NB-01, R-178). It is a thin face on the notebook
 * facade (mvp/notebook.ts): one save path for the whole product. A save is on screen at once, written to
 * /api/students/{sid}/notebook once per source id (the server's list is read first; a removed block comes back as its
 * next version), and kept in the "Not saved yet" queue, retried, when the server does not take it.
 * Sample data never posts. Nothing here is a model call; the text saved is what the page showed.
 */
import { proxy } from 'valtio/vanilla'
import { sid } from '@/api/client'
import { DOWN, isRemoved, listOrDown, type Save } from '@/riffs/notebook/v2/api'
import { skillOf } from '@/riffs/notebook/v1/data'
import { isStored, keepAndWait, toBody, type NbBlock, type NbKind } from '@/mvp/notebook'
import { onRemoval } from '@/mvp/notebook-edits'
import type { Author } from '@/base/ds/Notebook'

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
  /** Questions: yours, right, the worked solution, the options; a Plux answer: its citations. */
  extra?: Record<string, unknown>
}
/** `queued`: the server did not take it; it shows "Not saved yet" and retries on its own. */
export type SaveResult = 'saved' | 'already' | 'queued' | 'sample'

const KIND_IN: Record<Save['kind'], NbKind> = { text: 'text', 'own words': 'own', scene: 'scene', question: 'question', citation: 'citation' }
const AUTHOR_IN: Record<Save['author'], Author> = { student: 'you', verbatim: 'saved', plux: 'plux' }

const key = (student: string, source: string) => `${student}|${source}`
/** Sources known to be in this student's notebook, so a button reads "Saved" without asking again. */
export const kept = proxy<{ ids: Record<string, true> }>({ ids: {} })
export const isKept = (source: string, student = sid()) => !!kept.ids[key(student, source)] || isStored(source)
const mark = (student: string, source: string) => { kept.ids[key(student, source)] = true }
/** The Notebook screen removed a block: it is no longer "Saved", so saving it again brings it back. */
onRemoval((src, gone) => { if (gone) for (const k of Object.keys(kept.ids)) if (k.endsWith(`|${src}`)) delete kept.ids[k] })

/** The block this save puts in the notebook. The book is the skill's course when the notebook knows it. */
export function blockOf(item: NbItem): NbBlock {
  const home = skillOf(item.skill)?.course
  const x = item.extra ?? {}
  const options = Array.isArray(x.options) ? x.options.filter((o): o is string => typeof o === 'string') : undefined
  const { options: _options, answer: _answer, ...rest } = x
  const answer = typeof x.answer === 'number' ? x.answer : typeof x.right === 'string' && options ? options.indexOf(x.right) : -1
  return {
    id: `x-${item.source}`, kind: KIND_IN[item.kind], src: item.source, skill: item.skill, by: AUTHOR_IN[item.author], text: item.text, from: item.from,
    ...(options && answer >= 0 ? { ask: { options, right: answer } } : {}),
    extra: { ...(home ? { home } : {}), ...rest }
  }
}
/** The POST body. */
export const payload = (item: NbItem): Save => toBody(blockOf(item))

const loaded = new Map<string, Promise<void>>()
/** Reads the student's saved sources once, so a reload shows "Saved" on what is already there. A failed read is retried. */
export function loadKept(student = sid()): Promise<void> {
  let p = loaded.get(student)
  if (!p) {
    p = listOrDown(student).then((rows) => { if (rows !== DOWN) for (const r of rows) if (r.source_id && !isRemoved(r)) mark(student, r.source_id) })
    p.catch(() => loaded.delete(student))
    loaded.set(student, p)
  }
  return p
}

const inflight = new Map<string, Promise<SaveResult>>()
/** Awaits the server. `queued` when it did not reach it (the block waits as "Not saved yet"). `sample: true` posts nothing. */
export function saveToNotebook(item: NbItem, opts: { sample?: boolean; student?: string } = {}): Promise<SaveResult> {
  if (opts.sample) return Promise.resolve('sample')
  const student = opts.student ?? sid()
  const k = key(student, item.source)
  if (kept.ids[k]) return Promise.resolve('already')
  const running = inflight.get(k)
  if (running) return running
  const run = keepAndWait(blockOf(item)).then((r) => { if (r !== 'queued') mark(student, item.source); return r })
  inflight.set(k, run)
  const clear = () => inflight.delete(k)
  run.then(clear, clear)
  return run
}

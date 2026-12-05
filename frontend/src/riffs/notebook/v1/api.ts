/*
 * Notebook riff v1 on the backend (T259, T267): prototype/api/notebook.py, mounted at /api/students/{sid}/notebook.
 *   GET  ''                    latest version of each block, oldest block first
 *   POST ''                    no block_id: a new block at v1; with block_id: the next version of that block (an edit)
 *   GET  /{block_id}/versions  every version of one block, oldest first
 * No React and no toast here, so the adapters test plainly. The store decides what the screen does with a refusal.
 */
import { ApiError, get, post, sid } from '@/api/client'
import { BOOKS, type BookId, type Blk, type By, type Kind, type SceneId, type Version } from './data'

/** One row as notebook.py `_COLUMNS` returns it. */
export interface Row {
  block_id: string
  version: number
  kind: string
  source_id: string | null
  skill_id: string | null
  author: string
  content: Record<string, unknown> | null
  created_at: string
}
/** The POST body (notebook.py BlockSave). */
export interface Save {
  block_id?: string
  kind: 'text' | 'scene' | 'question' | 'citation' | 'own words'
  source_id: string | null
  skill_id: string | null
  author: 'student' | 'plux' | 'verbatim'
  content: Record<string, unknown>
}

const KINDS: Kind[] = ['text', 'own', 'scene', 'question', 'citation', 'side']
const AUTHOR_OUT: Record<By, Save['author']> = { you: 'student', saved: 'verbatim', plux: 'plux' }
const AUTHOR_IN: Record<string, By> = { student: 'you', verbatim: 'saved', plux: 'plux' }
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** A block the server holds. Sample blocks (b1, in-2, own-3 …) never are, so nothing about them is ever POSTed. */
export const isServerBlock = (b: Pick<Blk, 'id'>) => UUID.test(b.id)

const str = (x: unknown) => (typeof x === 'string' ? x : undefined)
const minutesAgo = (iso: string, now: number) => {
  const t = Date.parse(iso)
  return Number.isFinite(t) ? Math.max(0, (now - t) / 60000) : 0
}

/** Blk → POST body. `side` has no backend kind: it goes as `text` and keeps its own kind in content. */
export function toSave(b: Blk): Save {
  const kind: Save['kind'] = b.kind === 'own' ? 'own words' : b.kind === 'side' ? 'text' : b.kind
  const content: Record<string, unknown> = { kind: b.kind, text: b.text, from: b.from, home: b.home }
  for (const k of ['cite', 'scene', 'yours', 'right', 'options', 'answer', 'due'] as const) if (b[k] !== undefined) content[k] = b[k]
  return { ...(isServerBlock(b) ? { block_id: b.id } : {}), kind, source_id: b.src, skill_id: b.skill, author: AUTHOR_OUT[b.by], content }
}

/**
 * Row → Blk. Total: other screens may save other content shapes, and a throw here would turn a real notebook into
 * the sample, so every field has a default and an unknown home falls back to the first book.
 */
export function fromRow(r: Row, now = Date.now()): Blk {
  const c = r.content ?? {}
  const ck = str(c.kind) as Kind | undefined
  const kind: Kind = ck && KINDS.includes(ck) ? ck : r.kind === 'own words' ? 'own' : KINDS.includes(r.kind as Kind) ? (r.kind as Kind) : 'text'
  const home = str(c.home)
  const b: Blk = {
    id: r.block_id,
    kind,
    src: r.source_id ?? r.block_id,
    skill: r.skill_id ?? null,
    home: (home && BOOKS.some((k) => k.id === home) ? home : BOOKS[0]!.id) as BookId,
    by: AUTHOR_IN[r.author] ?? 'saved',
    // content.text is the router's convention (tests, uploads); studio's report card saves a scene as {title, report}.
    text: str(c.text) ?? str(c.title) ?? str(c.line) ?? str(c.q) ?? '',
    from: str(c.from) ?? 'Saved',
    at: minutesAgo(r.created_at, now),
  }
  if (str(c.cite)) b.cite = str(c.cite)
  if (str(c.scene)) b.scene = str(c.scene) as SceneId
  if (str(c.yours)) b.yours = str(c.yours)
  if (str(c.right)) b.right = str(c.right)
  if (str(c.due)) b.due = str(c.due)
  if (Array.isArray(c.options)) b.options = c.options.filter((x): x is string => typeof x === 'string')
  if (typeof c.answer === 'number') b.answer = c.answer
  return b
}

/**
 * An edit, built from the row as the server holds it: same kind, source and skill, every content key kept (an upload's
 * file, a studio card's report), only the words changed. Never from the screen's Blk, which drops what it can't show.
 */
export function editSave(r: Row, text: string): Save {
  return { block_id: r.block_id, kind: r.kind as Save['kind'], source_id: r.source_id, skill_id: r.skill_id, author: 'student', content: { ...(r.content ?? {}), text } }
}

export type LiveVersion = Version & { blk: string }
const whenOf = (iso: string, now: number) => {
  const m = minutesAgo(iso, now)
  return m < 2 ? 'Just now' : m < 60 ? `${Math.round(m)} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} d ago`
}
const short = (t: string) => (t.length > 48 ? `${t.slice(0, 47)}…` : t)

/**
 * Every block's versions as one notebook-wide history, newest first. The server numbers versions per block; the
 * screen's History numbers the whole notebook, so `n` is made here, in created_at order.
 */
export function historyOf(perBlock: Row[][], now = Date.now()): LiveVersion[] {
  const all = perBlock.flat().sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at) || a.version - b.version)
  return all
    .map((r, i) => {
      const b = fromRow(r, now)
      const what = r.version > 1 ? `Edited “${short(b.text)}” (v${r.version})` : b.kind === 'own' ? `Added your own line “${short(b.text)}”` : `Saved “${short(b.text)}”`
      return { n: i + 1, what, who: b.by, when: whenOf(r.created_at, now), book: b.home, blk: r.block_id }
    })
    .reverse()
}

export const listRows = (student = sid()) => get<Row[]>(`/api/students/${student}/notebook`)
export const saveRow = (body: Save, student = sid()) => post<Row>(`/api/students/${student}/notebook`, body)
export const versionRows = (blockId: string, student = sid()) => get<Row[]>(`/api/students/${student}/notebook/${blockId}/versions`)

/** Versions for each block; a block whose versions fail keeps its latest row, so one miss never blanks the history. */
export async function loadHistory(rows: Row[], student = sid()) {
  const per = await Promise.all(rows.map((r) => versionRows(r.block_id, student).catch(() => [r])))
  return historyOf(per)
}

/** The words a refused or failed write shows: the server's own detail when it sent one. */
export function whyNot(e: unknown) {
  if (e instanceof ApiError) {
    let detail = e.body
    try {
      const d = JSON.parse(e.body)?.detail
      detail = typeof d === 'string' ? d : Array.isArray(d) ? d.map((x) => x?.msg).filter(Boolean).join('; ') : e.body
    } catch {}
    return `Not saved (${e.status})${detail ? `: ${detail}` : ''}`
  }
  return 'Not saved: the server didn’t answer'
}

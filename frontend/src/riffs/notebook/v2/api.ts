/*
 * Notebook riff v2 on the backend (T259, T267): prototype/api/notebook.py, mounted at /api/students/{sid}/notebook.
 *   GET  ''                    latest version of each block, oldest block first
 *   POST ''                    no block_id: a new block at v1; with block_id: the next version of that block (an edit)
 *   GET  /history              every version of every block, oldest first (the History list, one GET)
 *   GET  /{block_id}/versions  every version of one block, oldest first (the re-check before an edit)
 *   DELETE /{block_id}         takes one block out, with all its versions (v2 never calls it: a removal is a new version, see removeSave)
 *   POST /restore {to_version} go back to History version n: appends versions, takes out later blocks (B2)
 *   POST /mixes {of}           a mix of 2+ books (membership only; 409 when it already exists), GET /mixes, DELETE /mixes/{id} (B3)
 *   GET  /search?q=&skill=&book=&source=  plain text match over the student's latest blocks (B5)
 * Rows saved by the tech lead's riffs-all page carry `content.ui` and `content.what`; both are read here.
 * No React and no toast here, so the adapters test plainly. The store decides what the screen does with a refusal.
 */
import { ApiError, api, get, post, sid } from '@/api/client'
import { BOOKS, type Book, type BookId, type Blk, type By, type Kind, type SceneId, type Version } from './data'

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

const KINDS: Kind[] = ['text', 'own', 'scene', 'question', 'citation']
/** Rows saved before NB-10 (or by other screens) may say `side`: it is a citation now, there is no sixth kind. */
const LEGACY: Record<string, Kind> = { side: 'citation' }
const AUTHOR_OUT: Record<By, Save['author']> = { you: 'student', saved: 'verbatim', plux: 'plux' }
const AUTHOR_IN: Record<string, By> = { student: 'you', verbatim: 'saved', plux: 'plux' }
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** A block the server holds. Sample blocks (b1, in-2, own-3 …) never are, so nothing about them is ever POSTed. */
export const isServerBlock = (b: Pick<Blk, 'id'>) => UUID.test(b.id)

/** The one upload call (uploads.py, behind FUNDA_NOTE_UPLOADS). A file goes as multipart; the server's own words for each
    refusal come back as a line to show. */
export interface UploadOut { id: string; filename: string; media_type: string; text: string; message: string | null }
export class UploadError extends Error {
  constructor(public code: 'consent' | 'off' | 'big' | 'type' | 'utf8' | 'down', line: string) { super(line) }
}
export async function uploadNote(file: File, onProgress?: (done: number) => void, student = sid()): Promise<UploadOut> {
  const form = new FormData()
  form.append('file', file)
  return new Promise<UploadOut>((resolve, reject) => {
    const x = new XMLHttpRequest()
    x.open('POST', `/api/students/${encodeURIComponent(student)}/notebook/uploads`)
    x.upload.onprogress = (e) => e.lengthComputable && onProgress?.(e.loaded / e.total)
    x.onerror = () => reject(new UploadError('down', 'The server could not be reached. Nothing was uploaded.'))
    x.onload = () => {
      if (x.status === 201) return resolve(JSON.parse(x.responseText) as UploadOut)
      const s = x.status
      if (s === 428) return reject(new UploadError('consent', 'Uploads need your OK first.'))
      if (s === 404) return reject(new UploadError('off', 'Uploads are switched off on this server.'))
      if (s === 413) return reject(new UploadError('big', 'That file is too big for the server (192 KB).'))
      if (s === 415) return reject(new UploadError('type', 'Only text notes (.txt, .md) and photos (PNG, JPEG, WebP) can be uploaded.'))
      if (s === 422) return reject(new UploadError('utf8', 'That text file is not UTF-8, so it could not be read.'))
      reject(new UploadError('down', 'The upload did not go through. Try again.'))
    }
    x.send(form)
  })
}
export const giveConsent = (consented: boolean, student = sid()) =>
  post<{ consented: boolean }>(`/api/students/${encodeURIComponent(student)}/notebook/consent`, { consented })

const str = (x: unknown) => (typeof x === 'string' ? x : undefined)
const minutesAgo = (iso: string, now: number) => {
  const t = Date.parse(iso)
  return Number.isFinite(t) ? Math.max(0, (now - t) / 60000) : 0
}

/** Blk → POST body. */
export function toSave(b: Blk): Save {
  const kind: Save['kind'] = b.kind === 'own' ? 'own words' : b.kind
  const content: Record<string, unknown> = { kind: b.kind, text: b.text, from: b.from, home: b.home }
  for (const k of ['cite', 'cites', 'scene', 'yours', 'right', 'options', 'answer', 'solution', 'due'] as const) if (b[k] !== undefined) content[k] = b[k]
  return { ...(isServerBlock(b) ? { block_id: b.id } : {}), kind, source_id: b.src, skill_id: b.skill, author: AUTHOR_OUT[b.by], content }
}

/**
 * Row → Blk. Total: other screens may save other content shapes, and a throw here would turn a real notebook into
 * the sample, so every field has a default and an unknown home falls back to the first book.
 */
export function fromRow(r: Row, now = Date.now()): Blk {
  const c = r.content ?? {}
  const ck = (str(c.kind) ?? str(c.ui)) as Kind | undefined
  const kind: Kind = ck && LEGACY[ck] ? LEGACY[ck]! : ck && KINDS.includes(ck) ? ck : r.kind === 'own words' ? 'own' : KINDS.includes(r.kind as Kind) ? (r.kind as Kind) : 'text'
  const home = str(c.home)
  const b: Blk = {
    id: r.block_id,
    kind,
    src: r.source_id ?? r.block_id,
    skill: r.skill_id ?? null,
    home: (home && BOOKS.some((k) => k.id === home) ? home : BOOKS[0]!.id) as BookId,
    by: AUTHOR_IN[r.author] ?? 'saved',
    // content.text is the router's convention (tests, uploads); studio's report card saves a scene as {title, report}.
    text: str(c.text) ?? str(c.title) ?? str(c.line) ?? str(c.q) ?? (str(c.filename) ? `${str(c.filename)}: no text was read from this file` : ''),
    from: str(c.from) ?? (str(c.filename) ? `Uploaded ${str(c.filename)}` : 'Saved'),
    at: minutesAgo(r.created_at, now),
  }
  if (str(c.cite)) b.cite = str(c.cite)
  if (Array.isArray(c.cites)) b.cites = c.cites.filter((x): x is string => typeof x === 'string')
  if (c.removed === true) b.removed = true
  if (str(c.scene)) b.scene = str(c.scene) as SceneId
  if (str(c.yours)) b.yours = str(c.yours)
  if (str(c.right)) b.right = str(c.right)
  if (str(c.due)) b.due = str(c.due)
  if (str(c.solution)) b.solution = str(c.solution)
  if (Array.isArray(c.options)) b.options = c.options.filter((x): x is string => typeof x === 'string')
  if (typeof c.answer === 'number') b.answer = c.answer
  return b
}

/**
 * An edit, built from the row as the server holds it: same kind, source and skill, every content key kept (an upload's
 * file, a studio card's report), only the words changed. Never from the screen's Blk, which drops what it can't show.
 */
export function editSave(r: Row, text: string, author: Save['author'] = 'student'): Save {
  // `what` is a History label (riffs-all rows set it); copied from v1 it would call this edit a save, so it is dropped.
  const { what: _what, ...content } = r.content ?? {}
  return { block_id: r.block_id, kind: r.kind as Save['kind'], source_id: r.source_id, skill_id: r.skill_id, author, content: { ...content, text } }
}

/**
 * Removing a student's block is a new version, never a DELETE (NB-05, NB-10): the row says `removed`, so every earlier
 * version stays on the server and History can bring the block back. The book hides a block whose newest version is removed.
 */
export function removeSave(r: Row, what: string): Save {
  return { block_id: r.block_id, kind: r.kind as Save['kind'], source_id: r.source_id, skill_id: r.skill_id, author: 'student', content: { ...(r.content ?? {}), removed: true, what } }
}
/** The next version that undoes a removal: the same words, no `removed`. */
export function bringBackSave(r: Row, what: string): Save {
  const { removed: _removed, ...content } = r.content ?? {}
  return { block_id: r.block_id, kind: r.kind as Save['kind'], source_id: r.source_id, skill_id: r.skill_id, author: r.author as Save['author'], content: { ...content, what } }
}

const short = (t: string) => (t.length > 48 ? `${t.slice(0, 47)}…` : t)
export type LiveVersion = Version & { blk: string }
const whenOf = (iso: string, now: number) => {
  const m = minutesAgo(iso, now)
  return m < 2 ? 'Just now' : m < 60 ? `${Math.round(m)} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} d ago`
}

/**
 * Every version row as one notebook-wide history, newest first. The server numbers versions per block; the screen's
 * History numbers the whole notebook, so `n` is made here, in created_at order. A row's own `what` wins.
 */
export function historyOf(rows: Row[], now = Date.now()): LiveVersion[] {
  const all = [...rows].sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at) || a.version - b.version)
  return all
    .map((r, i) => {
      const b = fromRow(r, now)
      const what = str(r.content?.what) ?? (r.version > 1 ? `Edited “${short(b.text)}” (v${r.version})` : b.kind === 'own' ? `Added your own line “${short(b.text)}”` : `Saved “${short(b.text)}”`)
      return { n: i + 1, what, who: b.by, when: whenOf(r.created_at, now), book: b.home, blk: r.block_id }
    })
    .reverse()
}

/** The student's own courses this term as books (GET /plan/semester: code, name, and the first topics each teaches by
 *  name). Empty when the call fails or the term lists none; the shelf then holds only Everything else. */
export async function courseBooks(student = sid()): Promise<Book[]> {
  const r = await get<{ semesters?: { current?: boolean; courses?: { code: string; name?: string; feeds?: string[] }[] }[] }>(`/api/students/${encodeURIComponent(student)}/plan/semester`)
  const sems = Array.isArray(r?.semesters) ? r.semesters : []
  const cur = sems.find((x) => x?.current) ?? sems[0]
  return (Array.isArray(cur?.courses) ? cur.courses : []).filter((c) => typeof c?.code === 'string')
    .map((c) => ({ id: c.code, title: c.name || c.code, kind: 'course' as const, code: c.code, order: Array.isArray(c.feeds) ? c.feeds.filter((x) => typeof x === 'string') : [] }))
}
export const listRows = (student = sid()) => get<Row[]>(`/api/students/${encodeURIComponent(student)}/notebook`)
export const saveRow = (body: Save, student = sid()) => post<Row>(`/api/students/${encodeURIComponent(student)}/notebook`, body)
export const versionRows = (blockId: string, student = sid()) => get<Row[]>(`/api/students/${encodeURIComponent(student)}/notebook/${encodeURIComponent(blockId)}/versions`)
export const historyRows = (student = sid()) => get<Row[]>(`/api/students/${encodeURIComponent(student)}/notebook/history`)
export const deleteRow = (blockId: string, student = sid()) => api<{ deleted: string }>(`/api/students/${encodeURIComponent(student)}/notebook/${encodeURIComponent(blockId)}`, { method: 'DELETE' })

/** POST /restore: the rows it appended and the block ids it took out. */
export interface Restored { to_version: number; restored: Row[]; removed: string[] }
export const restoreRows = (toVersion: number, student = sid()) => post<Restored>(`/api/students/${encodeURIComponent(student)}/notebook/restore`, { to_version: toVersion })

/** A mix as the server holds it: membership only. Title and syllabus order are made here (mixOrder, data.ts). */
export interface MixRow { id: string; kind: 'mix'; code: 'Mix'; of: string[]; created_at: string }
export const mixBook = (m: MixRow): Book => ({
  id: m.id,
  title: m.of.map((id) => BOOKS.find((b) => b.id === id)?.title.split(' ')[0] ?? id).join(' + '),
  kind: 'mix',
  code: 'Mix',
  of: m.of,
  order: [],
})
/** Total: a body that isn't a mix list gives no mixes, so a failed GET never costs the notebook. */
export const mixBooks = (rows: unknown): Book[] =>
  Array.isArray(rows) ? rows.filter((m): m is MixRow => typeof m?.id === 'string' && Array.isArray(m.of)).map(mixBook) : []
export const mixRows = (student = sid()) => get<MixRow[]>(`/api/students/${encodeURIComponent(student)}/notebook/mixes`)
export const makeMixRow = (of: string[], student = sid()) => post<MixRow>(`/api/students/${encodeURIComponent(student)}/notebook/mixes`, { of })
export const deleteMixRow = (id: string, student = sid()) => api<{ deleted: string }>(`/api/students/${encodeURIComponent(student)}/notebook/mixes/${encodeURIComponent(id)}`, { method: 'DELETE' })

/** GET /search: the blocks whose own text matches; book may be a course, goal or mix id. */
export interface SearchHit { block_id: string; version: number; kind: string; skill_id: string | null; book: string | null; snippet: string; source_id: string | null }
export const searchRows = (q: string, book?: string, student = sid()) =>
  get<{ results: SearchHit[] }>(`/api/students/${encodeURIComponent(student)}/notebook/search?q=${encodeURIComponent(q)}${book ? `&book=${encodeURIComponent(book)}` : ''}`)

/** The backend can't be reached at all: the only case where the sample stands in for the notebook. */
export const DOWN = Symbol('down')
/**
 * The list GET, telling "unreachable" apart from "answered with an error". liveOr (client.ts) can't: it samples on
 * every throw, so a 404 or 500 would show fake notes to a real student. Unreachable is a network error, a 502/503/504,
 * or an error with no content-type: Next's dev proxy answers a dead backend with a bare 500 and no headers, while
 * uvicorn always sends one. Any other error throws ApiError, and the store stays live with an error line.
 */
export async function listOrDown(student = sid()): Promise<Row[] | typeof DOWN> {
  const path = `/api/students/${student}/notebook`
  let res: Response
  try {
    res = await fetch(path)
  } catch (e) {
    console.warn('[funda] notebook: backend unreachable, using sample data', e)
    return DOWN
  }
  if (res.ok) return (await res.json()) as Row[]
  if ([502, 503, 504].includes(res.status) || !res.headers.get('content-type')) {
    console.warn(`[funda] notebook: backend unreachable (${res.status}), using sample data`)
    return DOWN
  }
  throw new ApiError(res.status, path, await res.text())
}

/** The words a refused or failed write shows: the server's own detail when it sent one. */
export function whyNot(e: unknown, verb = 'Not saved') {
  if (e instanceof ApiError) {
    let detail = e.body
    try {
      const d = JSON.parse(e.body)?.detail
      detail = typeof d === 'string' ? d : Array.isArray(d) ? d.map((x) => x?.msg).filter(Boolean).join('; ') : e.body
    } catch {}
    return `${verb} (${e.status})${detail ? `: ${detail}` : ''}`
  }
  return `${verb}: the server didn’t answer`
}

/** POST /draft: the server's cited passages for these skills (Make me notes). `no_notes` when it has none. */
export interface DraftOut {
  status: 'proposed' | 'no_notes'
  blocks: { kind: string; author: string; skill_id: string | null; source_id: string | null; content: Record<string, unknown> }[]
  missing_skill_ids: string[]
}
export const draftRows = (skillIds: string[], student = sid()) =>
  post<DraftOut>(`/api/students/${encodeURIComponent(student)}/notebook/draft`, { skill_ids: skillIds })

/* ── Saves from other screens (T297): the one write path for the Board, the deck, Arena and the dock ───────────────── */

export type Kept =
  | { state: 'saved' | 'already'; blockId: string }
  /** The backend can't be reached; the caller keeps the line as "Not saved yet" and retries. */
  | { state: 'offline' }
  /** The backend answered and refused; `why` is its words. */
  | { state: 'refused'; why: string }

const unreachable = (e: unknown) => !(e instanceof ApiError) || [502, 503, 504].includes(e.status)
/** A block whose newest version says `removed` is gone from every read (NB-05, NB-10). */
export const isRemoved = (r: Pick<Row, 'content'>) => r.content?.removed === true

/**
 * Keep one block in the student's notebook (POST /notebook). The same source twice keeps one block. A source whose
 * block was removed comes back as the next version of that block, not as a second block.
 */
export async function keepRow(body: Save, student = sid()): Promise<Kept> {
  try {
    const all = await listOrDown(student)
    if (all === DOWN) return { state: 'offline' }
    const held = body.source_id ? all.find((r) => r.source_id === body.source_id) : undefined
    if (held && !isRemoved(held)) return { state: 'already', blockId: held.block_id }
    const row = await saveRow(held ? { ...body, block_id: held.block_id } : body, student)
    return { state: 'saved', blockId: row.block_id }
  } catch (e) {
    return unreachable(e) ? { state: 'offline' } : { state: 'refused', why: whyNot(e) }
  }
}
